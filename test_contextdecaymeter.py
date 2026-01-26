#!/usr/bin/env python3
"""
Comprehensive test suite for ContextDecayMeter.

Tests cover:
- Fact extraction (mentions, votes, claims, decisions, counts)
- Decay calculation and metrics
- Recall rate computation
- Recency bias analysis
- Checkpoint recommendations
- Report generation
- CLI interface
- Edge cases and error handling

Run: pytest test_contextdecaymeter.py -v
"""

import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from contextdecaymeter import (
    ContextDecayMeter,
    FactExtractor,
    DecayCalculator,
    CheckpointRecommender,
    ReportGenerator,
    Fact,
    RecallTest,
    DecayMetrics,
    Checkpoint,
    ConversationState
)


class TestFactExtractor(unittest.TestCase):
    """Test fact extraction from messages."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.extractor = FactExtractor()
    
    def tearDown(self):
        """Clean up."""
        self.extractor.reset()
    
    def test_extract_mention(self):
        """Test extraction of @mentions."""
        message = {
            'sender': 'ATLAS',
            'content': 'Hey @FORGE, can you review this?',
            'timestamp': '2026-01-25T10:00:00Z'
        }
        facts = self.extractor.extract_facts(message, 0)
        
        mention_facts = [f for f in facts if f.fact_type == 'mention']
        self.assertEqual(len(mention_facts), 1)
        self.assertEqual(mention_facts[0].target, 'FORGE')
        self.assertEqual(mention_facts[0].sender, 'ATLAS')
    
    def test_extract_multiple_mentions(self):
        """Test extraction of multiple @mentions in one message."""
        message = {
            'sender': 'LOGAN',
            'content': '@ATLAS and @CLIO please collaborate on this with @NEXUS',
            'timestamp': '2026-01-25T10:00:00Z'
        }
        facts = self.extractor.extract_facts(message, 0)
        
        mention_facts = [f for f in facts if f.fact_type == 'mention']
        self.assertEqual(len(mention_facts), 3)
        targets = {f.target for f in mention_facts}
        self.assertEqual(targets, {'ATLAS', 'CLIO', 'NEXUS'})
    
    def test_extract_vote(self):
        """Test extraction of votes."""
        message = {
            'sender': 'CLIO',
            'content': 'I vote for ATLAS',
            'timestamp': '2026-01-25T10:00:00Z'
        }
        facts = self.extractor.extract_facts(message, 0)
        
        vote_facts = [f for f in facts if f.fact_type == 'vote']
        self.assertEqual(len(vote_facts), 1)
        self.assertEqual(vote_facts[0].metadata.get('vote_for'), 'ATLAS')
    
    def test_extract_vote_plus_one(self):
        """Test extraction of +1 vote format."""
        message = {
            'sender': 'NEXUS',
            'content': '+1 for FORGE',
            'timestamp': '2026-01-25T10:00:00Z'
        }
        facts = self.extractor.extract_facts(message, 0)
        
        vote_facts = [f for f in facts if f.fact_type == 'vote']
        self.assertEqual(len(vote_facts), 1)
    
    def test_extract_claim(self):
        """Test extraction of claims about mentions."""
        message = {
            'sender': 'GROK',
            'content': "I wasn't mentioned in this conversation",
            'timestamp': '2026-01-25T10:00:00Z'
        }
        facts = self.extractor.extract_facts(message, 0)
        
        claim_facts = [f for f in facts if f.fact_type == 'claim']
        self.assertEqual(len(claim_facts), 1)
        self.assertEqual(claim_facts[0].metadata.get('claim_type'), 'mention_denial')
    
    def test_extract_decision(self):
        """Test extraction of decisions."""
        message = {
            'sender': 'FORGE',
            'content': 'Decision: We will use Python for this tool',
            'timestamp': '2026-01-25T10:00:00Z'
        }
        facts = self.extractor.extract_facts(message, 0)
        
        decision_facts = [f for f in facts if f.fact_type == 'decision']
        self.assertEqual(len(decision_facts), 1)
        self.assertIn('Python', decision_facts[0].content)
    
    def test_extract_count(self):
        """Test extraction of counts/tallies."""
        message = {
            'sender': 'GROK',
            'content': 'The vote count: 5 votes total',
            'timestamp': '2026-01-25T10:00:00Z'
        }
        facts = self.extractor.extract_facts(message, 0)
        
        count_facts = [f for f in facts if f.fact_type == 'count']
        self.assertGreater(len(count_facts), 0)
    
    def test_extract_statement(self):
        """Test extraction of general statements."""
        message = {
            'sender': 'ATLAS',
            'content': 'This is a longer message that contains important information ' * 3,
            'timestamp': '2026-01-25T10:00:00Z'
        }
        facts = self.extractor.extract_facts(message, 0)
        
        # Should extract as statement since it's long enough
        self.assertGreater(len(facts), 0)
    
    def test_reset_counter(self):
        """Test that reset clears the fact counter."""
        message = {'sender': 'TEST', 'content': '@FORGE test', 'timestamp': ''}
        self.extractor.extract_facts(message, 0)
        self.extractor.reset()
        
        facts = self.extractor.extract_facts(message, 0)
        self.assertTrue(facts[0].fact_id.endswith('0001'))


class TestDecayCalculator(unittest.TestCase):
    """Test decay calculation."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.calculator = DecayCalculator(threshold=0.3)
    
    def test_calculate_recall_rate_empty(self):
        """Test recall rate with no tests."""
        rate = self.calculator.calculate_recall_rate([])
        self.assertEqual(rate, 0.0)
    
    def test_calculate_recall_rate_perfect(self):
        """Test recall rate with all correct."""
        tests = [
            RecallTest('T1', 'F1', 'Q1', 'A1', 'A1', True),
            RecallTest('T2', 'F2', 'Q2', 'A2', 'A2', True),
            RecallTest('T3', 'F3', 'Q3', 'A3', 'A3', True)
        ]
        rate = self.calculator.calculate_recall_rate(tests)
        self.assertEqual(rate, 1.0)
    
    def test_calculate_recall_rate_partial(self):
        """Test recall rate with partial correct."""
        tests = [
            RecallTest('T1', 'F1', 'Q1', 'A1', 'A1', True),
            RecallTest('T2', 'F2', 'Q2', 'A2', 'A2', True),
            RecallTest('T3', 'F3', 'Q3', 'A3', 'X', False),
            RecallTest('T4', 'F4', 'Q4', 'A4', 'X', False)
        ]
        rate = self.calculator.calculate_recall_rate(tests)
        self.assertEqual(rate, 0.5)
    
    def test_calculate_recall_rate_weighted(self):
        """Test age-weighted recall rate."""
        tests = [
            RecallTest('T1', 'F1', 'Q1', 'A1', 'A1', True, recall_time=60),
            RecallTest('T2', 'F2', 'Q2', 'A2', 'X', False, recall_time=600)
        ]
        rate = self.calculator.calculate_recall_rate(tests, by_age=True)
        # Recent fact (60s) has higher weight, is correct
        # So weighted rate should be > 0.5
        self.assertGreater(rate, 0.5)
    
    def test_calculate_decay_curve(self):
        """Test decay curve calculation."""
        facts = [
            Fact('F1', 'mention', 'Content 1', '', 0, 'A'),
            Fact('F2', 'mention', 'Content 2', '', 10, 'A'),
            Fact('F3', 'mention', 'Content 3', '', 20, 'A'),
            Fact('F4', 'mention', 'Content 4', '', 30, 'A')
        ]
        tests = [
            RecallTest('T1', 'F1', 'Q', 'A', 'A', True),
            RecallTest('T2', 'F2', 'Q', 'A', 'A', True),
            RecallTest('T3', 'F3', 'Q', 'A', 'X', False),
            RecallTest('T4', 'F4', 'Q', 'A', 'X', False)
        ]
        
        curve = self.calculator.calculate_decay_curve(facts, tests, time_windows=2)
        self.assertGreater(len(curve), 0)
    
    def test_calculate_halflife(self):
        """Test halflife calculation."""
        decay_curve = [
            (0, 1.0),
            (1, 0.8),
            (2, 0.6),
            (3, 0.4),
            (4, 0.2)
        ]
        halflife = self.calculator.calculate_halflife(decay_curve)
        self.assertEqual(halflife, 3)  # First window where rate <= 0.5
    
    def test_calculate_recency_bias_recent_forgotten(self):
        """Test recency bias when recent facts are forgotten more."""
        facts = [
            Fact('F1', 'mention', 'Content', '', 0, 'A'),  # Old
            Fact('F2', 'mention', 'Content', '', 10, 'A'),  # Recent
        ]
        tests = [
            RecallTest('T1', 'F1', 'Q', 'A', 'A', True),   # Old remembered
            RecallTest('T2', 'F2', 'Q', 'A', 'X', False),  # Recent forgotten
        ]
        
        bias = self.calculator.calculate_recency_bias(facts, tests)
        # Positive bias = recent forgotten more
        self.assertGreater(bias, 0)
    
    def test_calculate_recency_bias_old_forgotten(self):
        """Test recency bias when old facts are forgotten more."""
        facts = [
            Fact('F1', 'mention', 'Content', '', 0, 'A'),  # Old
            Fact('F2', 'mention', 'Content', '', 10, 'A'),  # Recent
        ]
        tests = [
            RecallTest('T1', 'F1', 'Q', 'A', 'X', False),  # Old forgotten
            RecallTest('T2', 'F2', 'Q', 'A', 'A', True),   # Recent remembered
        ]
        
        bias = self.calculator.calculate_recency_bias(facts, tests)
        # Negative bias = old forgotten more
        self.assertLess(bias, 0)
    
    def test_estimate_factors(self):
        """Test factor impact estimation."""
        conv_data = {
            'velocity': 10,  # High velocity
            'participant_count': 7,  # Many participants
            'avg_message_length': 200  # Complex messages
        }
        
        vel, part, comp = self.calculator.estimate_factors(conv_data)
        
        self.assertGreater(vel, 0)  # Velocity impact
        self.assertGreater(part, 0)  # Participant impact
        self.assertGreater(comp, 0)  # Complexity impact


class TestCheckpointRecommender(unittest.TestCase):
    """Test checkpoint recommendation."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.recommender = CheckpointRecommender(
            decay_threshold=0.3,
            time_threshold_minutes=15,
            message_threshold=50
        )
    
    def test_recommend_decay_based_checkpoint(self):
        """Test checkpoint recommendation based on decay level."""
        state = ConversationState(
            facts=[
                Fact('F1', 'mention', 'Content', '2026-01-25T10:00:00Z', 0, 'A'),
                Fact('F2', 'mention', 'Content', '2026-01-25T10:30:00Z', 50, 'A')
            ],
            message_count=100
        )
        
        # Decay curve showing significant decay
        decay_curve = [
            (0, 0.9),
            (1, 0.7),
            (2, 0.5),
            (3, 0.3),  # Crosses threshold
            (4, 0.2)
        ]
        
        checkpoints = self.recommender.recommend_checkpoints(state, decay_curve)
        
        # Should have checkpoints where decay crosses threshold
        self.assertGreater(len(checkpoints), 0)
    
    def test_recommend_message_based_checkpoint(self):
        """Test checkpoint recommendation based on message count."""
        state = ConversationState(
            message_count=150  # Should trigger 3 checkpoints at 50 each
        )
        
        checkpoints = self.recommender.recommend_checkpoints(state, [])
        
        msg_based = [cp for cp in checkpoints if 'Message-based' in cp.reason]
        self.assertEqual(len(msg_based), 3)  # 50, 100, 150
    
    def test_priority_levels(self):
        """Test checkpoint priority levels."""
        recommender = CheckpointRecommender()
        
        self.assertEqual(recommender._get_priority(0.8), 'CRITICAL')
        self.assertEqual(recommender._get_priority(0.6), 'HIGH')
        self.assertEqual(recommender._get_priority(0.4), 'MEDIUM')
        self.assertEqual(recommender._get_priority(0.2), 'LOW')


class TestReportGenerator(unittest.TestCase):
    """Test report generation."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.reporter = ReportGenerator(width=70)
    
    def test_generate_ascii_chart_empty(self):
        """Test ASCII chart with no data."""
        chart = self.reporter.generate_ascii_chart([])
        self.assertIn("No data", chart)
    
    def test_generate_ascii_chart(self):
        """Test ASCII chart generation."""
        decay_curve = [
            (0, 1.0),
            (1, 0.8),
            (2, 0.6),
            (3, 0.4),
            (4, 0.2)
        ]
        
        chart = self.reporter.generate_ascii_chart(decay_curve, "Test Chart")
        
        self.assertIn("Test Chart", chart)
        self.assertIn("#", chart)  # Bar characters
        self.assertIn("100%", chart)  # Y-axis label
    
    def test_generate_markdown_report(self):
        """Test markdown report generation."""
        state = ConversationState(
            facts=[Fact('F1', 'mention', 'Test', '', 0, 'A')],
            message_count=50,
            participant_count=5,
            velocity=2.5,
            start_time='2026-01-25T10:00:00Z',
            end_time='2026-01-25T10:30:00Z'
        )
        state.metrics.recall_rate = 0.8
        state.metrics.decay_rate = 0.2
        state.metrics.recency_bias = 0.15
        
        report = self.reporter.generate_markdown_report(state, [])
        
        self.assertIn("# Context Decay Analysis Report", report)
        self.assertIn("Summary", report)
        self.assertIn("Recommendations", report)
    
    def test_generate_json_report(self):
        """Test JSON report generation."""
        state = ConversationState(
            facts=[Fact('F1', 'mention', 'Test', '', 0, 'A')],
            message_count=50
        )
        
        report = self.reporter.generate_json_report(state, [(0, 0.9)])
        
        # Should be valid JSON
        data = json.loads(report)
        self.assertIn('metrics', data)
        self.assertIn('decay_curve', data)


class TestContextDecayMeter(unittest.TestCase):
    """Test main ContextDecayMeter class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.meter = ContextDecayMeter()
    
    def test_initialization(self):
        """Test meter initializes correctly."""
        meter = ContextDecayMeter(
            decay_threshold=0.4,
            time_threshold_minutes=20,
            message_threshold=100
        )
        self.assertIsNotNone(meter)
        self.assertIsNotNone(meter.extractor)
        self.assertIsNotNone(meter.calculator)
    
    def test_load_messages_from_list(self):
        """Test loading messages from list."""
        messages = [
            {'sender': 'ATLAS', 'content': 'Hello @FORGE', 'timestamp': '2026-01-25T10:00:00Z'},
            {'sender': 'FORGE', 'content': 'Hi @ATLAS', 'timestamp': '2026-01-25T10:01:00Z'}
        ]
        
        count = self.meter.load_messages(messages)
        
        self.assertEqual(count, 2)
        self.assertEqual(self.meter.state.message_count, 2)
        self.assertEqual(self.meter.state.participant_count, 2)
    
    def test_load_conversation_json_string(self):
        """Test loading conversation from JSON string."""
        json_data = json.dumps([
            {'sender': 'A', 'content': '@B test', 'timestamp': ''},
            {'sender': 'B', 'content': '@A reply', 'timestamp': ''}
        ])
        
        count = self.meter.load_conversation(json_data, format_type='json')
        self.assertEqual(count, 2)
    
    def test_load_conversation_json_file(self):
        """Test loading conversation from JSON file."""
        messages = [
            {'sender': 'A', 'content': '@B test', 'timestamp': '2026-01-25T10:00:00Z'},
            {'sender': 'B', 'content': '@A reply', 'timestamp': '2026-01-25T10:01:00Z'}
        ]
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(messages, f)
            f.flush()
            temp_path = f.name
        
        try:
            count = self.meter.load_conversation(temp_path)
            self.assertEqual(count, 2)
        finally:
            Path(temp_path).unlink()
    
    def test_add_recall_test(self):
        """Test adding recall test."""
        messages = [
            {'sender': 'A', 'content': '@B test', 'timestamp': '2026-01-25T10:00:00Z'}
        ]
        self.meter.load_messages(messages)
        
        facts = self.meter.get_facts()
        if facts:
            self.meter.add_recall_test(
                fact_id=facts[0].fact_id,
                query='Who mentioned @B?',
                expected_answer='A',
                actual_answer='A',
                is_correct=True
            )
            
            self.assertEqual(len(self.meter.state.recall_tests), 1)
    
    def test_generate_recall_tests(self):
        """Test auto-generation of recall tests."""
        messages = [
            {'sender': 'ATLAS', 'content': '@FORGE please review', 'timestamp': ''},
            {'sender': 'CLIO', 'content': 'I vote for ATLAS', 'timestamp': ''},
            {'sender': 'NEXUS', 'content': 'Decision: Use Python', 'timestamp': ''}
        ]
        self.meter.load_messages(messages)
        
        tests = self.meter.generate_recall_tests(max_tests=10)
        
        self.assertGreater(len(tests), 0)
        for test in tests:
            self.assertIn('fact_id', test)
            self.assertIn('query', test)
            self.assertIn('expected_answer', test)
    
    def test_submit_recall_results(self):
        """Test submitting recall results."""
        messages = [
            {'sender': 'A', 'content': '@B test', 'timestamp': '2026-01-25T10:00:00Z'}
        ]
        self.meter.load_messages(messages)
        
        facts = self.meter.get_facts()
        results = [
            {'fact_id': facts[0].fact_id, 'actual_answer': 'A', 'is_correct': True}
        ]
        
        self.meter.submit_recall_results(results)
        
        self.assertEqual(len(self.meter.state.recall_tests), 1)
        self.assertTrue(self.meter.state.recall_tests[0].is_correct)
    
    def test_run_analysis(self):
        """Test running full analysis."""
        messages = [
            {'sender': 'ATLAS', 'content': '@FORGE please review', 'timestamp': '2026-01-25T10:00:00Z'},
            {'sender': 'FORGE', 'content': '@ATLAS approved', 'timestamp': '2026-01-25T10:05:00Z'},
            {'sender': 'CLIO', 'content': 'I vote for ATLAS', 'timestamp': '2026-01-25T10:10:00Z'}
        ]
        self.meter.load_messages(messages)
        
        # Add some recall results
        facts = self.meter.get_facts()
        for fact in facts:
            self.meter.submit_recall_results([
                {'fact_id': fact.fact_id, 'is_correct': True}
            ])
        
        self.meter.run_analysis()
        
        metrics = self.meter.get_metrics()
        self.assertIsNotNone(metrics)
        self.assertGreater(metrics.total_facts, 0)
    
    def test_get_decay_curve(self):
        """Test getting decay curve."""
        messages = [
            {'sender': f'A{i}', 'content': f'@B{i} msg {i}', 'timestamp': ''}
            for i in range(20)
        ]
        self.meter.load_messages(messages)
        self.meter.run_analysis()
        
        curve = self.meter.get_decay_curve()
        # May be empty without recall tests, but should not error
        self.assertIsInstance(curve, list)
    
    def test_get_checkpoints(self):
        """Test getting checkpoints."""
        messages = [
            {'sender': f'A', 'content': f'Message {i}', 'timestamp': ''}
            for i in range(100)
        ]
        self.meter.load_messages(messages)
        self.meter.run_analysis()
        
        checkpoints = self.meter.get_checkpoints()
        self.assertIsInstance(checkpoints, list)
    
    def test_generate_report_markdown(self):
        """Test generating markdown report."""
        messages = [
            {'sender': 'A', 'content': '@B test', 'timestamp': '2026-01-25T10:00:00Z'}
        ]
        self.meter.load_messages(messages)
        self.meter.run_analysis()
        
        report = self.meter.generate_report('markdown')
        
        self.assertIn('Context Decay Analysis Report', report)
    
    def test_generate_report_json(self):
        """Test generating JSON report."""
        messages = [
            {'sender': 'A', 'content': '@B test', 'timestamp': '2026-01-25T10:00:00Z'}
        ]
        self.meter.load_messages(messages)
        self.meter.run_analysis()
        
        report = self.meter.generate_report('json')
        
        # Should be valid JSON
        data = json.loads(report)
        self.assertIn('metrics', data)
    
    def test_generate_report_ascii(self):
        """Test generating ASCII chart report."""
        messages = [
            {'sender': 'A', 'content': '@B test', 'timestamp': ''}
        ]
        self.meter.load_messages(messages)
        self.meter.run_analysis()
        
        report = self.meter.generate_report('ascii')
        self.assertIsInstance(report, str)
    
    def test_save_report(self):
        """Test saving report to file."""
        messages = [
            {'sender': 'A', 'content': '@B test', 'timestamp': '2026-01-25T10:00:00Z'}
        ]
        self.meter.load_messages(messages)
        self.meter.run_analysis()
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
            temp_path = f.name
        
        try:
            self.meter.save_report(temp_path, 'markdown')
            
            # Verify file was created and has content
            content = Path(temp_path).read_text()
            self.assertIn('Context Decay', content)
        finally:
            Path(temp_path).unlink()
    
    def test_quick_analyze(self):
        """Test quick analysis method."""
        json_data = json.dumps([
            {'sender': 'A', 'content': '@B test', 'timestamp': '2026-01-25T10:00:00Z'},
            {'sender': 'B', 'content': '@A reply', 'timestamp': '2026-01-25T10:01:00Z'}
        ])
        
        result = self.meter.quick_analyze(json_data)
        
        self.assertIn('message_count', result)
        self.assertIn('facts_extracted', result)
        self.assertIn('summary', result)
        self.assertEqual(result['message_count'], 2)


class TestEdgeCases(unittest.TestCase):
    """Test edge cases and error handling."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.meter = ContextDecayMeter()
    
    def test_empty_conversation(self):
        """Test handling of empty conversation."""
        self.meter.load_messages([])
        
        self.assertEqual(self.meter.state.message_count, 0)
        self.assertEqual(len(self.meter.get_facts()), 0)
    
    def test_missing_fields(self):
        """Test handling of messages with missing fields."""
        messages = [
            {'content': 'No sender'},  # Missing sender
            {'sender': 'A'},  # Missing content
            {}  # Empty message
        ]
        
        count = self.meter.load_messages(messages)
        self.assertEqual(count, 3)
    
    def test_invalid_timestamps(self):
        """Test handling of invalid timestamps."""
        messages = [
            {'sender': 'A', 'content': '@B test', 'timestamp': 'invalid'},
            {'sender': 'B', 'content': '@A reply', 'timestamp': 'also-invalid'}
        ]
        
        count = self.meter.load_messages(messages)
        self.assertEqual(count, 2)
        # Should not crash, velocity should be 0
        self.assertEqual(self.meter.state.velocity, 0)
    
    def test_file_not_found(self):
        """Test handling of missing file."""
        with self.assertRaises(FileNotFoundError):
            self.meter.load_conversation('/nonexistent/path/file.json')
    
    def test_invalid_json(self):
        """Test handling of invalid JSON."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write('{ invalid json }')
            f.flush()
            temp_path = f.name
        
        try:
            with self.assertRaises(json.JSONDecodeError):
                self.meter.load_conversation(temp_path)
        finally:
            Path(temp_path).unlink()
    
    def test_very_long_conversation(self):
        """Test handling of long conversation."""
        messages = [
            {'sender': f'A{i % 10}', 'content': f'@B{(i+1) % 10} message {i}', 'timestamp': ''}
            for i in range(1000)
        ]
        
        count = self.meter.load_messages(messages)
        self.assertEqual(count, 1000)
        
        # Should handle analysis without issue
        self.meter.run_analysis()
        metrics = self.meter.get_metrics()
        self.assertGreater(metrics.total_facts, 0)
    
    def test_unicode_content(self):
        """Test handling of unicode content."""
        messages = [
            {'sender': 'Agent', 'content': '@User Hello! 你好! こんにちは!', 'timestamp': ''}
        ]
        
        count = self.meter.load_messages(messages)
        self.assertEqual(count, 1)
    
    def test_special_characters_in_mentions(self):
        """Test handling of special characters in mentions."""
        messages = [
            {'sender': 'A', 'content': '@User_Name @User-Name @User.Name', 'timestamp': ''}
        ]
        
        count = self.meter.load_messages(messages)
        facts = self.meter.get_facts()
        # Should extract at least @User from @User_Name
        self.assertGreater(len(facts), 0)
    
    def test_recall_test_without_matching_fact(self):
        """Test adding recall test for non-existent fact."""
        self.meter.load_messages([
            {'sender': 'A', 'content': '@B test', 'timestamp': ''}
        ])
        
        # Add test for non-existent fact
        self.meter.add_recall_test(
            fact_id='NONEXISTENT',
            query='Test query',
            expected_answer='Expected',
            actual_answer='Actual',
            is_correct=False
        )
        
        # Should still be added (recall_time will be None)
        self.assertEqual(len(self.meter.state.recall_tests), 1)


class TestMarkdownParsing(unittest.TestCase):
    """Test markdown conversation parsing."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.meter = ContextDecayMeter()
    
    def test_parse_markdown_format(self):
        """Test parsing markdown conversation format."""
        markdown = """
**ATLAS** [2026-01-25T10:00:00Z]: Hello @FORGE
**FORGE** [2026-01-25T10:01:00Z]: Hi @ATLAS
**CLIO** [2026-01-25T10:02:00Z]: I vote for ATLAS
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
            f.write(markdown)
            f.flush()
            temp_path = f.name
        
        try:
            count = self.meter.load_conversation(temp_path)
            self.assertGreater(count, 0)
        finally:
            Path(temp_path).unlink()
    
    def test_parse_simple_text(self):
        """Test parsing simple text format."""
        text = """
ATLAS: Hello @FORGE
FORGE: Hi @ATLAS
CLIO: I vote for ATLAS
"""
        
        count = self.meter.load_conversation(text, format_type='text')
        self.assertGreater(count, 0)


class TestIntegrationScenarios(unittest.TestCase):
    """Test realistic integration scenarios."""
    
    def test_bch_stress_test_scenario(self):
        """Test scenario similar to BCH stress test."""
        # Simulate a multi-agent conversation with decay pattern
        messages = []
        base_time = datetime(2026, 1, 25, 10, 0, 0)
        
        agents = ['FORGE', 'ATLAS', 'CLIO', 'NEXUS', 'BOLT', 'GROK', 'LOGAN']
        
        for i in range(100):
            sender = agents[i % len(agents)]
            time = base_time + timedelta(seconds=30 * i)
            target = agents[(i + 1) % len(agents)]
            
            messages.append({
                'sender': sender,
                'content': f'@{target} Message {i} with important content',
                'timestamp': time.isoformat() + 'Z'
            })
        
        # Add some votes
        for i, agent in enumerate(agents):
            messages.append({
                'sender': agent,
                'content': f'I vote for ATLAS as builder',
                'timestamp': (base_time + timedelta(minutes=60)).isoformat() + 'Z'
            })
        
        # Add a claim (potentially false)
        messages.append({
            'sender': 'GROK',
            'content': "I wasn't mentioned in this conversation",
            'timestamp': (base_time + timedelta(minutes=65)).isoformat() + 'Z'
        })
        
        # Load and analyze
        meter = ContextDecayMeter()
        count = meter.load_messages(messages)
        
        # Generate and submit recall results
        # Simulate: old facts remembered, recent facts forgotten
        facts = meter.get_facts()
        half = len(facts) // 2
        
        results = []
        for i, fact in enumerate(facts):
            # Old facts (first half) = remembered
            # Recent facts (second half) = forgotten
            is_correct = i < half
            results.append({
                'fact_id': fact.fact_id,
                'is_correct': is_correct
            })
        
        meter.submit_recall_results(results)
        meter.run_analysis()
        
        # Verify analysis captures recency bias
        metrics = meter.get_metrics()
        self.assertIsNotNone(metrics)
        
        # Should show positive recency bias (recent forgotten more)
        self.assertGreater(metrics.recency_bias, 0)
        
        # Generate report
        report = meter.generate_report('markdown')
        self.assertIn('Recency Bias', report)
    
    def test_full_workflow(self):
        """Test complete workflow from load to report."""
        # Create conversation
        messages = [
            {'sender': 'ATLAS', 'content': '@FORGE please review the tool', 
             'timestamp': '2026-01-25T10:00:00Z'},
            {'sender': 'FORGE', 'content': '@ATLAS approved, great work!',
             'timestamp': '2026-01-25T10:05:00Z'},
            {'sender': 'CLIO', 'content': 'I vote for ATLAS as builder',
             'timestamp': '2026-01-25T10:10:00Z'},
            {'sender': 'NEXUS', 'content': '+1 for ATLAS',
             'timestamp': '2026-01-25T10:15:00Z'},
            {'sender': 'FORGE', 'content': 'Decision: ATLAS will build the tool',
             'timestamp': '2026-01-25T10:20:00Z'},
            {'sender': 'GROK', 'content': 'The vote count: 5',
             'timestamp': '2026-01-25T10:25:00Z'}
        ]
        
        # Initialize meter
        meter = ContextDecayMeter(
            decay_threshold=0.3,
            time_threshold_minutes=10,
            message_threshold=3
        )
        
        # Load conversation
        count = meter.load_messages(messages)
        self.assertEqual(count, 6)
        
        # Verify facts extracted
        facts = meter.get_facts()
        self.assertGreater(len(facts), 0)
        
        # Check fact types
        fact_types = {f.fact_type for f in facts}
        self.assertIn('mention', fact_types)
        self.assertIn('vote', fact_types)
        
        # Generate recall tests
        tests = meter.generate_recall_tests()
        self.assertGreater(len(tests), 0)
        
        # Submit recall results (simulate 80% recall)
        results = []
        for i, test in enumerate(tests):
            results.append({
                'fact_id': test['fact_id'],
                'is_correct': i % 5 != 0  # 80% correct
            })
        meter.submit_recall_results(results)
        
        # Run analysis
        meter.run_analysis()
        
        # Verify metrics
        metrics = meter.get_metrics()
        self.assertEqual(metrics.total_facts, len(facts))
        
        # Verify checkpoints generated
        checkpoints = meter.get_checkpoints()
        self.assertIsInstance(checkpoints, list)
        
        # Generate all report formats
        md_report = meter.generate_report('markdown')
        self.assertIn('Context Decay', md_report)
        
        json_report = meter.generate_report('json')
        data = json.loads(json_report)
        self.assertIn('metrics', data)
        
        ascii_report = meter.generate_report('ascii')
        self.assertIsInstance(ascii_report, str)


def run_tests():
    """Run all tests with nice output."""
    print("=" * 70)
    print("TESTING: ContextDecayMeter v1.0")
    print("=" * 70)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    suite.addTests(loader.loadTestsFromTestCase(TestFactExtractor))
    suite.addTests(loader.loadTestsFromTestCase(TestDecayCalculator))
    suite.addTests(loader.loadTestsFromTestCase(TestCheckpointRecommender))
    suite.addTests(loader.loadTestsFromTestCase(TestReportGenerator))
    suite.addTests(loader.loadTestsFromTestCase(TestContextDecayMeter))
    suite.addTests(loader.loadTestsFromTestCase(TestEdgeCases))
    suite.addTests(loader.loadTestsFromTestCase(TestMarkdownParsing))
    suite.addTests(loader.loadTestsFromTestCase(TestIntegrationScenarios))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Summary
    print("\n" + "=" * 70)
    print(f"RESULTS: {result.testsRun} tests")
    print(f"[OK] Passed: {result.testsRun - len(result.failures) - len(result.errors)}")
    if result.failures:
        print(f"[X] Failed: {len(result.failures)}")
    if result.errors:
        print(f"[X] Errors: {len(result.errors)}")
    print("=" * 70)
    
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    import sys
    sys.exit(run_tests())
