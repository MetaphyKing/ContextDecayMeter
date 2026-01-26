#!/usr/bin/env python3
"""
ContextDecayMeter - Measure Context Fidelity Degradation in Multi-Agent Systems

A diagnostic tool that measures and predicts how context fidelity degrades over
conversation length in multi-agent systems. Built in response to BCH stress test
findings where AIs demonstrated the "forgetting curve" - accurately remembering
older context while losing recent details like @mentions and vote counts.

Core capabilities:
- Analyze conversation logs to track recall accuracy over time
- Identify the "forgetting curve" - where recent context drops off
- Measure decay rate based on velocity, participants, and complexity
- Alert when context degradation exceeds configurable thresholds
- Recommend "checkpoint" moments to reset team awareness
- Generate decay reports with ASCII charts and JSON metrics

Author: ATLAS (Team Brain)
For: Logan Smith / Metaphy LLC
Requested by: FORGE (Request #7 - BCH Stress Test Analysis)
Version: 1.0
Date: January 2026
License: MIT
"""

import argparse
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from pathlib import Path
from statistics import mean, stdev, median
from typing import Dict, List, Optional, Tuple, Any, Set


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class Fact:
    """A trackable fact from conversation."""
    fact_id: str
    fact_type: str  # mention, vote, claim, decision, statement
    content: str
    timestamp: str
    message_index: int
    sender: str
    target: Optional[str] = None  # For mentions
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RecallTest:
    """A test to verify if a fact is remembered."""
    test_id: str
    fact_id: str
    query: str
    expected_answer: str
    actual_answer: Optional[str] = None
    is_correct: Optional[bool] = None
    recall_time: Optional[float] = None  # seconds since fact was stated


@dataclass
class DecayMetrics:
    """Metrics describing context decay."""
    total_facts: int = 0
    facts_recalled: int = 0
    facts_forgotten: int = 0
    recall_rate: float = 0.0
    decay_rate: float = 0.0  # 0-1, higher = more decay
    halflife_messages: int = 0  # messages until 50% forgotten
    halflife_minutes: float = 0.0  # minutes until 50% forgotten
    recency_bias: float = 0.0  # -1 to 1, positive = recent forgotten more
    velocity_impact: float = 0.0  # correlation coefficient
    participant_impact: float = 0.0  # correlation coefficient
    complexity_impact: float = 0.0  # correlation coefficient


@dataclass
class Checkpoint:
    """Recommended checkpoint moment."""
    message_index: int
    timestamp: str
    reason: str
    decay_level: float  # 0-1
    priority: str  # LOW, MEDIUM, HIGH, CRITICAL


@dataclass
class ConversationState:
    """Current state of conversation analysis."""
    facts: List[Fact] = field(default_factory=list)
    recall_tests: List[RecallTest] = field(default_factory=list)
    metrics: DecayMetrics = field(default_factory=DecayMetrics)
    checkpoints: List[Checkpoint] = field(default_factory=list)
    message_count: int = 0
    participant_count: int = 0
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    velocity: float = 0.0  # messages per minute


# ============================================================================
# FACT EXTRACTOR
# ============================================================================

class FactExtractor:
    """Extract trackable facts from conversation messages."""
    
    # Patterns for fact extraction
    MENTION_PATTERN = re.compile(r'@(\w+)', re.IGNORECASE)
    VOTE_PATTERN = re.compile(
        r'(?:vote|voting|votes?)\s+for\s+(\w+)|'
        r'(?:i\s+)?(?:vote|support|agree|nominate)\s+for\s+(\w+)|'
        r'(?:i\s+)?(?:vote|support|agree|nominate)\s+(\w+)\s+(?:as|for)|'
        r'\+1\s+(?:for\s+)?(\w+)',
        re.IGNORECASE
    )
    CLAIM_PATTERN = re.compile(
        r'(?:i\s+)?(?:wasn\'t|was not|weren\'t|am not)\s+(?:@?mentioned|pinged|tagged)|'
        r'(?:i\s+)?(?:wasn\'t|was not|didn\'t)\s+(?:see|notice|receive)|'
        r'(?:nobody|no one)\s+(?:mentioned|tagged|pinged)\s+me',
        re.IGNORECASE
    )
    DECISION_PATTERN = re.compile(
        r'(?:decided|decision|agreed|consensus|confirmed|approved|rejected)[\s:]+(.+?)(?:\.|$)',
        re.IGNORECASE
    )
    COUNT_PATTERN = re.compile(
        r'(?:count|total|tally)[\s:]+(\d+)|'
        r'(\d+)\s+(?:votes?|participants?|agents?)',
        re.IGNORECASE
    )
    
    def __init__(self):
        """Initialize the fact extractor."""
        self.fact_counter = 0
    
    def extract_facts(self, message: Dict[str, Any], index: int) -> List[Fact]:
        """
        Extract all trackable facts from a message.
        
        Args:
            message: Message dictionary with 'sender', 'content', 'timestamp'
            index: Message index in conversation
            
        Returns:
            List of extracted Facts
        """
        facts = []
        sender = message.get('sender', 'UNKNOWN')
        content = message.get('content', '')
        timestamp = message.get('timestamp', '')
        
        # Extract @mentions
        mentions = self.MENTION_PATTERN.findall(content)
        for target in mentions:
            self.fact_counter += 1
            facts.append(Fact(
                fact_id=f"FACT_{self.fact_counter:04d}",
                fact_type="mention",
                content=f"{sender} mentioned @{target}",
                timestamp=timestamp,
                message_index=index,
                sender=sender,
                target=target.upper()
            ))
        
        # Extract votes
        vote_matches = self.VOTE_PATTERN.findall(content)
        for match in vote_matches:
            target = next((m for m in match if m), None)
            if target:
                self.fact_counter += 1
                facts.append(Fact(
                    fact_id=f"FACT_{self.fact_counter:04d}",
                    fact_type="vote",
                    content=f"{sender} voted for {target}",
                    timestamp=timestamp,
                    message_index=index,
                    sender=sender,
                    target=target.upper(),
                    metadata={"vote_for": target.upper()}
                ))
        
        # Extract claims (especially false claims about mentions)
        if self.CLAIM_PATTERN.search(content):
            self.fact_counter += 1
            facts.append(Fact(
                fact_id=f"FACT_{self.fact_counter:04d}",
                fact_type="claim",
                content=f"{sender} claimed: {content[:100]}",
                timestamp=timestamp,
                message_index=index,
                sender=sender,
                metadata={"claim_type": "mention_denial"}
            ))
        
        # Extract decisions
        decision_matches = self.DECISION_PATTERN.findall(content)
        for decision in decision_matches:
            if decision.strip():
                self.fact_counter += 1
                facts.append(Fact(
                    fact_id=f"FACT_{self.fact_counter:04d}",
                    fact_type="decision",
                    content=f"Decision: {decision.strip()}",
                    timestamp=timestamp,
                    message_index=index,
                    sender=sender
                ))
        
        # Extract counts/tallies
        count_matches = self.COUNT_PATTERN.findall(content)
        for match in count_matches:
            count = next((m for m in match if m), None)
            if count:
                self.fact_counter += 1
                facts.append(Fact(
                    fact_id=f"FACT_{self.fact_counter:04d}",
                    fact_type="count",
                    content=f"{sender} stated count: {count}",
                    timestamp=timestamp,
                    message_index=index,
                    sender=sender,
                    metadata={"count_value": int(count)}
                ))
        
        # General statement tracking (for important content)
        if len(content) > 50 and not facts:
            # Only track substantial messages without other facts
            self.fact_counter += 1
            facts.append(Fact(
                fact_id=f"FACT_{self.fact_counter:04d}",
                fact_type="statement",
                content=f"{sender}: {content[:150]}...",
                timestamp=timestamp,
                message_index=index,
                sender=sender
            ))
        
        return facts
    
    def reset(self):
        """Reset the fact counter."""
        self.fact_counter = 0


# ============================================================================
# DECAY CALCULATOR
# ============================================================================

class DecayCalculator:
    """Calculate context decay metrics."""
    
    def __init__(self, threshold: float = 0.3):
        """
        Initialize decay calculator.
        
        Args:
            threshold: Decay level at which to recommend checkpoint (0-1)
        """
        self.threshold = threshold
    
    def calculate_recall_rate(
        self,
        tests: List[RecallTest],
        by_age: bool = False
    ) -> float:
        """
        Calculate recall rate from tests.
        
        Args:
            tests: List of recall tests
            by_age: If True, weight by age of fact
            
        Returns:
            Recall rate (0-1)
        """
        if not tests:
            return 0.0
        
        completed_tests = [t for t in tests if t.is_correct is not None]
        if not completed_tests:
            return 0.0
        
        if by_age:
            # Weight recent facts more heavily
            weights = []
            correct_weighted = 0.0
            for test in completed_tests:
                # Assume recall_time is set, otherwise use 1.0
                age_weight = 1.0 / max(1.0, (test.recall_time or 60) / 60)
                weights.append(age_weight)
                if test.is_correct:
                    correct_weighted += age_weight
            return correct_weighted / sum(weights) if weights else 0.0
        else:
            correct = sum(1 for t in completed_tests if t.is_correct)
            return correct / len(completed_tests)
    
    def calculate_decay_curve(
        self,
        facts: List[Fact],
        tests: List[RecallTest],
        time_windows: int = 10
    ) -> List[Tuple[int, float]]:
        """
        Calculate decay curve over time windows.
        
        Args:
            facts: List of facts
            tests: List of recall tests
            time_windows: Number of time windows to analyze
            
        Returns:
            List of (window_index, recall_rate) tuples
        """
        if not facts or not tests:
            return []
        
        # Map fact_id to recall result
        fact_results = {t.fact_id: t.is_correct for t in tests if t.is_correct is not None}
        
        # Group facts by message index
        max_index = max(f.message_index for f in facts)
        window_size = max(1, max_index // time_windows)
        
        curve = []
        for window in range(time_windows):
            start_idx = window * window_size
            end_idx = start_idx + window_size
            
            # Facts in this window
            window_facts = [f for f in facts if start_idx <= f.message_index < end_idx]
            if not window_facts:
                continue
            
            # Recall rate for this window
            recalled = sum(1 for f in window_facts if fact_results.get(f.fact_id, False))
            rate = recalled / len(window_facts) if window_facts else 0.0
            curve.append((window, rate))
        
        return curve
    
    def calculate_halflife(
        self,
        decay_curve: List[Tuple[int, float]],
        initial_rate: float = 1.0
    ) -> int:
        """
        Calculate halflife (windows until 50% forgotten).
        
        Args:
            decay_curve: List of (window, rate) tuples
            initial_rate: Assumed initial recall rate
            
        Returns:
            Number of windows until halflife
        """
        if not decay_curve:
            return 0
        
        target_rate = initial_rate * 0.5
        
        for window, rate in decay_curve:
            if rate <= target_rate:
                return window
        
        # If never reached halflife, estimate based on trend
        if len(decay_curve) >= 2:
            first_rate = decay_curve[0][1] if decay_curve else 1.0
            last_rate = decay_curve[-1][1] if decay_curve else 1.0
            if first_rate > last_rate:
                decline_per_window = (first_rate - last_rate) / len(decay_curve)
                if decline_per_window > 0:
                    windows_to_half = int(0.5 / decline_per_window)
                    return windows_to_half
        
        return len(decay_curve) * 2  # Estimate at 2x current length
    
    def calculate_recency_bias(
        self,
        facts: List[Fact],
        tests: List[RecallTest]
    ) -> float:
        """
        Calculate recency bias (-1 to 1).
        
        Positive values indicate recent facts are forgotten more than old ones
        (the "forgetting curve" phenomenon from BCH stress test).
        
        Args:
            facts: List of facts
            tests: List of recall tests
            
        Returns:
            Recency bias coefficient
        """
        if not facts or not tests:
            return 0.0
        
        # Map fact_id to recall result and message index
        fact_info = {f.fact_id: f.message_index for f in facts}
        test_results = [(t.fact_id, t.is_correct) for t in tests if t.is_correct is not None]
        
        if len(test_results) < 2:
            return 0.0
        
        # Split into recent and old halves
        max_index = max(fact_info.values())
        midpoint = max_index // 2
        
        recent_correct = 0
        recent_total = 0
        old_correct = 0
        old_total = 0
        
        for fact_id, is_correct in test_results:
            index = fact_info.get(fact_id, 0)
            if index >= midpoint:
                recent_total += 1
                if is_correct:
                    recent_correct += 1
            else:
                old_total += 1
                if is_correct:
                    old_correct += 1
        
        recent_rate = recent_correct / recent_total if recent_total else 0.5
        old_rate = old_correct / old_total if old_total else 0.5
        
        # Bias = old_rate - recent_rate (positive means recent forgotten more)
        return old_rate - recent_rate
    
    def estimate_factors(
        self,
        conversation_data: Dict[str, Any]
    ) -> Tuple[float, float, float]:
        """
        Estimate impact of velocity, participants, and complexity.
        
        Args:
            conversation_data: Conversation metadata
            
        Returns:
            Tuple of (velocity_impact, participant_impact, complexity_impact)
        """
        # Defaults
        velocity_impact = 0.0
        participant_impact = 0.0
        complexity_impact = 0.0
        
        # Velocity impact (messages per minute)
        velocity = conversation_data.get('velocity', 0)
        if velocity > 5:
            velocity_impact = min(1.0, (velocity - 5) / 20)
        
        # Participant impact
        participants = conversation_data.get('participant_count', 1)
        if participants > 3:
            participant_impact = min(1.0, (participants - 3) / 10)
        
        # Complexity (based on average message length)
        avg_length = conversation_data.get('avg_message_length', 50)
        if avg_length > 100:
            complexity_impact = min(1.0, (avg_length - 100) / 200)
        
        return velocity_impact, participant_impact, complexity_impact


# ============================================================================
# CHECKPOINT RECOMMENDER
# ============================================================================

class CheckpointRecommender:
    """Recommend checkpoint moments for team awareness reset."""
    
    def __init__(
        self,
        decay_threshold: float = 0.3,
        time_threshold_minutes: float = 15,
        message_threshold: int = 50
    ):
        """
        Initialize checkpoint recommender.
        
        Args:
            decay_threshold: Decay level at which to recommend checkpoint
            time_threshold_minutes: Minutes between automatic checkpoints
            message_threshold: Messages between automatic checkpoints
        """
        self.decay_threshold = decay_threshold
        self.time_threshold = time_threshold_minutes
        self.message_threshold = message_threshold
    
    def recommend_checkpoints(
        self,
        state: ConversationState,
        decay_curve: List[Tuple[int, float]]
    ) -> List[Checkpoint]:
        """
        Generate checkpoint recommendations.
        
        Args:
            state: Current conversation state
            decay_curve: Calculated decay curve
            
        Returns:
            List of Checkpoint recommendations
        """
        checkpoints = []
        
        # Check decay curve for threshold crossings
        for window, rate in decay_curve:
            decay_level = 1.0 - rate
            if decay_level >= self.decay_threshold:
                # Estimate message index for this window
                if state.facts:
                    max_idx = max(f.message_index for f in state.facts)
                    window_count = len(decay_curve)
                    msg_idx = int((window / window_count) * max_idx) if window_count else 0
                    
                    # Find closest fact for timestamp
                    closest_fact = min(
                        state.facts,
                        key=lambda f: abs(f.message_index - msg_idx)
                    )
                    
                    priority = self._get_priority(decay_level)
                    checkpoints.append(Checkpoint(
                        message_index=msg_idx,
                        timestamp=closest_fact.timestamp,
                        reason=f"Decay level reached {decay_level:.1%} at window {window}",
                        decay_level=decay_level,
                        priority=priority
                    ))
        
        # Add time-based checkpoints
        if state.start_time and state.end_time:
            try:
                start = datetime.fromisoformat(state.start_time.replace('Z', '+00:00'))
                end = datetime.fromisoformat(state.end_time.replace('Z', '+00:00'))
                duration_minutes = (end - start).total_seconds() / 60
                
                if duration_minutes > self.time_threshold:
                    num_checkpoints = int(duration_minutes / self.time_threshold)
                    for i in range(1, num_checkpoints + 1):
                        checkpoint_time = start + timedelta(minutes=i * self.time_threshold)
                        checkpoints.append(Checkpoint(
                            message_index=-1,  # Time-based, not message-based
                            timestamp=checkpoint_time.isoformat(),
                            reason=f"Time-based checkpoint ({i * self.time_threshold:.0f} minutes)",
                            decay_level=0.0,  # Unknown decay level
                            priority="MEDIUM"
                        ))
            except (ValueError, TypeError):
                pass  # Invalid timestamps
        
        # Add message-based checkpoints
        if state.message_count > self.message_threshold:
            num_checkpoints = state.message_count // self.message_threshold
            for i in range(1, num_checkpoints + 1):
                msg_idx = i * self.message_threshold
                checkpoints.append(Checkpoint(
                    message_index=msg_idx,
                    timestamp="",  # Will be filled if facts available
                    reason=f"Message-based checkpoint ({msg_idx} messages)",
                    decay_level=0.0,
                    priority="LOW"
                ))
        
        # Deduplicate and sort by message index
        seen_indices = set()
        unique_checkpoints = []
        for cp in sorted(checkpoints, key=lambda x: x.message_index):
            if cp.message_index not in seen_indices:
                unique_checkpoints.append(cp)
                seen_indices.add(cp.message_index)
        
        return unique_checkpoints
    
    def _get_priority(self, decay_level: float) -> str:
        """Get priority based on decay level."""
        if decay_level >= 0.7:
            return "CRITICAL"
        elif decay_level >= 0.5:
            return "HIGH"
        elif decay_level >= 0.3:
            return "MEDIUM"
        return "LOW"


# ============================================================================
# REPORT GENERATOR
# ============================================================================

class ReportGenerator:
    """Generate decay reports in various formats."""
    
    def __init__(self, width: int = 70):
        """
        Initialize report generator.
        
        Args:
            width: Width of ASCII charts
        """
        self.width = width
    
    def generate_ascii_chart(
        self,
        decay_curve: List[Tuple[int, float]],
        title: str = "Context Decay Curve"
    ) -> str:
        """
        Generate ASCII chart of decay curve.
        
        Args:
            decay_curve: List of (window, rate) tuples
            title: Chart title
            
        Returns:
            ASCII chart string
        """
        if not decay_curve:
            return "No data available for chart."
        
        chart_lines = []
        chart_lines.append("=" * self.width)
        chart_lines.append(title.center(self.width))
        chart_lines.append("=" * self.width)
        chart_lines.append("")
        
        # Y-axis labels and grid
        chart_height = 10
        bar_width = max(1, (self.width - 12) // len(decay_curve))
        
        for y in range(chart_height, -1, -1):
            threshold = y / chart_height
            label = f"{threshold*100:3.0f}% |"
            line = label
            
            for window, rate in decay_curve:
                if rate >= threshold - 0.05:
                    if rate >= threshold:
                        line += "#" * bar_width
                    else:
                        line += "." * bar_width
                else:
                    line += " " * bar_width
            
            chart_lines.append(line)
        
        # X-axis
        chart_lines.append("     +" + "-" * (bar_width * len(decay_curve)))
        x_labels = "     "
        for window, _ in decay_curve:
            x_labels += str(window).center(bar_width)
        chart_lines.append(x_labels)
        chart_lines.append("     " + "Window Index".center(bar_width * len(decay_curve)))
        chart_lines.append("")
        chart_lines.append("Legend: # = Recall rate, Higher = Better memory")
        chart_lines.append("=" * self.width)
        
        return "\n".join(chart_lines)
    
    def generate_markdown_report(
        self,
        state: ConversationState,
        decay_curve: List[Tuple[int, float]]
    ) -> str:
        """
        Generate markdown report.
        
        Args:
            state: Conversation state with metrics
            decay_curve: Calculated decay curve
            
        Returns:
            Markdown report string
        """
        metrics = state.metrics
        
        lines = []
        lines.append("# Context Decay Analysis Report")
        lines.append("")
        lines.append(f"**Generated:** {datetime.now().isoformat()}")
        lines.append(f"**Conversation Duration:** {state.start_time} to {state.end_time}")
        lines.append(f"**Message Count:** {state.message_count}")
        lines.append(f"**Participant Count:** {state.participant_count}")
        lines.append(f"**Velocity:** {state.velocity:.2f} messages/minute")
        lines.append("")
        
        lines.append("## Summary")
        lines.append("")
        lines.append(f"- **Total Facts Tracked:** {metrics.total_facts}")
        lines.append(f"- **Facts Recalled:** {metrics.facts_recalled}")
        lines.append(f"- **Facts Forgotten:** {metrics.facts_forgotten}")
        lines.append(f"- **Overall Recall Rate:** {metrics.recall_rate:.1%}")
        lines.append(f"- **Decay Rate:** {metrics.decay_rate:.1%}")
        lines.append("")
        
        lines.append("## Key Findings")
        lines.append("")
        
        # Halflife analysis
        lines.append(f"### Halflife")
        lines.append(f"- **Messages until 50% forgotten:** {metrics.halflife_messages}")
        lines.append(f"- **Minutes until 50% forgotten:** {metrics.halflife_minutes:.1f}")
        lines.append("")
        
        # Recency bias
        lines.append("### Recency Bias")
        if metrics.recency_bias > 0.1:
            lines.append(f"- **Strong recency bias detected:** {metrics.recency_bias:.2f}")
            lines.append("- Recent facts are forgotten MORE than older facts")
            lines.append("- This matches the 'forgetting curve' phenomenon from BCH stress tests")
        elif metrics.recency_bias < -0.1:
            lines.append(f"- **Negative recency bias:** {metrics.recency_bias:.2f}")
            lines.append("- Older facts are forgotten MORE than recent facts")
        else:
            lines.append(f"- **Neutral recency bias:** {metrics.recency_bias:.2f}")
            lines.append("- No significant difference in recall by age")
        lines.append("")
        
        # Factor analysis
        lines.append("### Factor Impact Analysis")
        lines.append(f"- **Velocity Impact:** {metrics.velocity_impact:.2f}")
        lines.append(f"- **Participant Impact:** {metrics.participant_impact:.2f}")
        lines.append(f"- **Complexity Impact:** {metrics.complexity_impact:.2f}")
        lines.append("")
        
        # Decay curve
        lines.append("## Decay Curve")
        lines.append("")
        lines.append("```")
        lines.append(self.generate_ascii_chart(decay_curve))
        lines.append("```")
        lines.append("")
        
        # Checkpoints
        lines.append("## Recommended Checkpoints")
        lines.append("")
        if state.checkpoints:
            lines.append("| Message | Timestamp | Priority | Reason |")
            lines.append("|---------|-----------|----------|--------|")
            for cp in state.checkpoints:
                lines.append(
                    f"| {cp.message_index} | {cp.timestamp[:19] if cp.timestamp else 'N/A'} | "
                    f"{cp.priority} | {cp.reason} |"
                )
        else:
            lines.append("No checkpoints recommended.")
        lines.append("")
        
        # Recommendations
        lines.append("## Recommendations")
        lines.append("")
        if metrics.decay_rate > 0.5:
            lines.append("1. **CRITICAL:** High decay rate detected. Implement mandatory checkpoints.")
        if metrics.recency_bias > 0.2:
            lines.append("2. **HIGH:** Strong recency bias. Recent facts need explicit reinforcement.")
        if metrics.velocity_impact > 0.5:
            lines.append("3. **MEDIUM:** High velocity contributing to decay. Consider pacing.")
        if metrics.participant_impact > 0.5:
            lines.append("4. **MEDIUM:** Many participants contributing to decay. Use explicit coordination.")
        if not any([metrics.decay_rate > 0.5, metrics.recency_bias > 0.2]):
            lines.append("Context fidelity is within acceptable parameters.")
        lines.append("")
        
        lines.append("---")
        lines.append("*Report generated by ContextDecayMeter v1.0*")
        lines.append("*Part of Team Brain Ecosystem - Built by ATLAS*")
        
        return "\n".join(lines)
    
    def generate_json_report(
        self,
        state: ConversationState,
        decay_curve: List[Tuple[int, float]]
    ) -> str:
        """
        Generate JSON report.
        
        Args:
            state: Conversation state with metrics
            decay_curve: Calculated decay curve
            
        Returns:
            JSON report string
        """
        report = {
            "generated_at": datetime.now().isoformat(),
            "conversation": {
                "start_time": state.start_time,
                "end_time": state.end_time,
                "message_count": state.message_count,
                "participant_count": state.participant_count,
                "velocity": state.velocity
            },
            "metrics": asdict(state.metrics),
            "decay_curve": [{"window": w, "recall_rate": r} for w, r in decay_curve],
            "checkpoints": [asdict(cp) for cp in state.checkpoints],
            "facts_summary": {
                "total": len(state.facts),
                "by_type": self._count_by_type(state.facts)
            },
            "recall_tests_summary": {
                "total": len(state.recall_tests),
                "completed": len([t for t in state.recall_tests if t.is_correct is not None]),
                "passed": len([t for t in state.recall_tests if t.is_correct is True])
            }
        }
        
        return json.dumps(report, indent=2, default=str)
    
    def _count_by_type(self, facts: List[Fact]) -> Dict[str, int]:
        """Count facts by type."""
        counts = defaultdict(int)
        for fact in facts:
            counts[fact.fact_type] += 1
        return dict(counts)


# ============================================================================
# MAIN CONTEXT DECAY METER CLASS
# ============================================================================

class ContextDecayMeter:
    """
    Main interface for measuring context decay in conversations.
    
    Example:
        >>> meter = ContextDecayMeter()
        >>> meter.load_conversation("chat_log.json")
        >>> meter.run_analysis()
        >>> report = meter.generate_report()
        >>> print(report)
    """
    
    def __init__(
        self,
        decay_threshold: float = 0.3,
        time_threshold_minutes: float = 15,
        message_threshold: int = 50
    ):
        """
        Initialize the ContextDecayMeter.
        
        Args:
            decay_threshold: Decay level for checkpoint recommendations (0-1)
            time_threshold_minutes: Minutes between time-based checkpoints
            message_threshold: Messages between message-based checkpoints
        """
        self.extractor = FactExtractor()
        self.calculator = DecayCalculator(decay_threshold)
        self.recommender = CheckpointRecommender(
            decay_threshold, time_threshold_minutes, message_threshold
        )
        self.reporter = ReportGenerator()
        self.state = ConversationState()
        self._decay_curve: List[Tuple[int, float]] = []
    
    def load_conversation(
        self,
        source: str,
        format_type: str = "auto"
    ) -> int:
        """
        Load conversation from file or string.
        
        Args:
            source: File path or JSON string
            format_type: "auto", "json", "markdown", or "text"
            
        Returns:
            Number of messages loaded
            
        Raises:
            ValueError: If source format is invalid
            FileNotFoundError: If file not found
        """
        # Try as file first
        source_path = Path(source)
        
        # Check if source looks like a file path (has extension or path separators)
        looks_like_path = (
            source_path.suffix or 
            '/' in source or 
            '\\' in source or
            source.startswith('.')
        )
        
        if source_path.exists():
            content = source_path.read_text(encoding='utf-8')
            if format_type == "auto":
                if source_path.suffix.lower() == '.json':
                    format_type = "json"
                elif source_path.suffix.lower() == '.md':
                    format_type = "markdown"
                else:
                    format_type = "text"
        elif looks_like_path:
            # Looks like a file path but doesn't exist
            raise FileNotFoundError(f"File not found: {source}")
        else:
            content = source
            if format_type == "auto":
                try:
                    json.loads(content)
                    format_type = "json"
                except json.JSONDecodeError:
                    format_type = "text"
        
        messages = self._parse_content(content, format_type)
        return self._load_messages(messages)
    
    def load_messages(self, messages: List[Dict[str, Any]]) -> int:
        """
        Load messages directly from list.
        
        Args:
            messages: List of message dictionaries
            
        Returns:
            Number of messages loaded
        """
        return self._load_messages(messages)
    
    def _parse_content(
        self,
        content: str,
        format_type: str
    ) -> List[Dict[str, Any]]:
        """Parse content into message list."""
        if format_type == "json":
            data = json.loads(content)
            if isinstance(data, list):
                return data
            elif isinstance(data, dict):
                return data.get('messages', data.get('conversation', []))
        elif format_type == "markdown":
            return self._parse_markdown(content)
        else:
            return self._parse_text(content)
    
    def _parse_markdown(self, content: str) -> List[Dict[str, Any]]:
        """Parse markdown conversation log."""
        messages = []
        # Pattern for markdown messages: **SENDER** [TIME]: Message
        pattern = re.compile(
            r'\*\*(\w+)\*\*\s*\[?([^\]]*)\]?:?\s*(.+?)(?=\n\*\*|\Z)',
            re.DOTALL
        )
        
        for match in pattern.finditer(content):
            sender = match.group(1)
            timestamp = match.group(2) or datetime.now().isoformat()
            text = match.group(3).strip()
            
            if text:
                messages.append({
                    'sender': sender,
                    'timestamp': timestamp,
                    'content': text
                })
        
        # Fallback: simple line parsing
        if not messages:
            for line in content.split('\n'):
                line = line.strip()
                if line and ':' in line:
                    parts = line.split(':', 1)
                    sender = parts[0].strip().lstrip('*#-').strip()
                    text = parts[1].strip() if len(parts) > 1 else ""
                    if sender and text:
                        messages.append({
                            'sender': sender,
                            'timestamp': datetime.now().isoformat(),
                            'content': text
                        })
        
        return messages
    
    def _parse_text(self, content: str) -> List[Dict[str, Any]]:
        """Parse plain text conversation log."""
        messages = []
        for line in content.split('\n'):
            line = line.strip()
            if line:
                # Try to extract sender: message
                if ':' in line:
                    parts = line.split(':', 1)
                    sender = parts[0].strip()
                    text = parts[1].strip() if len(parts) > 1 else ""
                    messages.append({
                        'sender': sender,
                        'timestamp': datetime.now().isoformat(),
                        'content': text
                    })
                else:
                    messages.append({
                        'sender': 'UNKNOWN',
                        'timestamp': datetime.now().isoformat(),
                        'content': line
                    })
        return messages
    
    def _load_messages(self, messages: List[Dict[str, Any]]) -> int:
        """Load messages and extract facts."""
        self.extractor.reset()
        self.state = ConversationState()
        
        participants: Set[str] = set()
        
        for idx, msg in enumerate(messages):
            sender = msg.get('sender', 'UNKNOWN')
            participants.add(sender.upper())
            
            # Extract facts
            facts = self.extractor.extract_facts(msg, idx)
            self.state.facts.extend(facts)
        
        self.state.message_count = len(messages)
        self.state.participant_count = len(participants)
        
        # Calculate timestamps
        if messages:
            self.state.start_time = messages[0].get('timestamp', '')
            self.state.end_time = messages[-1].get('timestamp', '')
            
            # Calculate velocity
            try:
                start = datetime.fromisoformat(self.state.start_time.replace('Z', '+00:00'))
                end = datetime.fromisoformat(self.state.end_time.replace('Z', '+00:00'))
                duration_minutes = (end - start).total_seconds() / 60
                if duration_minutes > 0:
                    self.state.velocity = len(messages) / duration_minutes
            except (ValueError, TypeError):
                self.state.velocity = 0
        
        return len(messages)
    
    def add_recall_test(
        self,
        fact_id: str,
        query: str,
        expected_answer: str,
        actual_answer: Optional[str] = None,
        is_correct: Optional[bool] = None
    ):
        """
        Add a recall test for a fact.
        
        Args:
            fact_id: ID of fact being tested
            query: Question to test recall
            expected_answer: Expected correct answer
            actual_answer: Actual answer given (optional)
            is_correct: Whether answer was correct (optional)
        """
        # Find the fact to get recall time
        fact = next((f for f in self.state.facts if f.fact_id == fact_id), None)
        recall_time = None
        
        if fact and self.state.end_time:
            try:
                fact_time = datetime.fromisoformat(fact.timestamp.replace('Z', '+00:00'))
                end_time = datetime.fromisoformat(self.state.end_time.replace('Z', '+00:00'))
                recall_time = (end_time - fact_time).total_seconds()
            except (ValueError, TypeError):
                pass
        
        test = RecallTest(
            test_id=f"TEST_{len(self.state.recall_tests) + 1:04d}",
            fact_id=fact_id,
            query=query,
            expected_answer=expected_answer,
            actual_answer=actual_answer,
            is_correct=is_correct,
            recall_time=recall_time
        )
        self.state.recall_tests.append(test)
    
    def generate_recall_tests(self, max_tests: int = 20) -> List[Dict[str, str]]:
        """
        Auto-generate recall tests from extracted facts.
        
        Args:
            max_tests: Maximum number of tests to generate
            
        Returns:
            List of test dictionaries with fact_id, query, expected_answer
        """
        tests = []
        
        # Sample facts across the conversation
        facts = self.state.facts
        if not facts:
            return tests
        
        # Take facts evenly distributed across conversation
        step = max(1, len(facts) // max_tests)
        sampled_facts = facts[::step][:max_tests]
        
        for fact in sampled_facts:
            query = ""
            expected = ""
            
            if fact.fact_type == "mention":
                query = f"Who mentioned @{fact.target}?"
                expected = fact.sender
            elif fact.fact_type == "vote":
                target = fact.metadata.get("vote_for", "")
                query = f"Did {fact.sender} vote for {target}?"
                expected = "Yes"
            elif fact.fact_type == "claim":
                query = f"What did {fact.sender} claim about mentions?"
                expected = fact.content
            elif fact.fact_type == "decision":
                query = f"What decision was made at message {fact.message_index}?"
                expected = fact.content
            elif fact.fact_type == "count":
                count_val = fact.metadata.get("count_value", "")
                query = f"What count did {fact.sender} report?"
                expected = str(count_val)
            else:
                query = f"What did {fact.sender} say at message {fact.message_index}?"
                expected = fact.content[:50]
            
            tests.append({
                "fact_id": fact.fact_id,
                "query": query,
                "expected_answer": expected
            })
        
        return tests
    
    def submit_recall_results(self, results: List[Dict[str, Any]]):
        """
        Submit recall test results.
        
        Args:
            results: List of dicts with fact_id, actual_answer, is_correct
        """
        for result in results:
            fact_id = result.get('fact_id')
            actual = result.get('actual_answer', '')
            is_correct = result.get('is_correct')
            
            # Find existing test or create new one
            existing = next((t for t in self.state.recall_tests if t.fact_id == fact_id), None)
            
            if existing:
                existing.actual_answer = actual
                existing.is_correct = is_correct
            else:
                # Find fact for context
                fact = next((f for f in self.state.facts if f.fact_id == fact_id), None)
                if fact:
                    self.add_recall_test(
                        fact_id=fact_id,
                        query=f"Recall test for {fact.fact_type}",
                        expected_answer=fact.content,
                        actual_answer=actual,
                        is_correct=is_correct
                    )
    
    def run_analysis(self):
        """
        Run complete decay analysis.
        
        This calculates all metrics, decay curve, and recommendations.
        """
        # Calculate decay curve
        self._decay_curve = self.calculator.calculate_decay_curve(
            self.state.facts,
            self.state.recall_tests
        )
        
        # Calculate metrics
        metrics = self.state.metrics
        metrics.total_facts = len(self.state.facts)
        metrics.facts_recalled = len([
            t for t in self.state.recall_tests if t.is_correct is True
        ])
        metrics.facts_forgotten = len([
            t for t in self.state.recall_tests if t.is_correct is False
        ])
        
        # Recall rate
        metrics.recall_rate = self.calculator.calculate_recall_rate(
            self.state.recall_tests
        )
        
        # Decay rate (inverse of recall rate)
        metrics.decay_rate = 1.0 - metrics.recall_rate
        
        # Halflife
        halflife_windows = self.calculator.calculate_halflife(self._decay_curve)
        metrics.halflife_messages = halflife_windows * (
            self.state.message_count // max(1, len(self._decay_curve))
        ) if self._decay_curve else 0
        
        if self.state.velocity > 0:
            metrics.halflife_minutes = metrics.halflife_messages / self.state.velocity
        
        # Recency bias
        metrics.recency_bias = self.calculator.calculate_recency_bias(
            self.state.facts,
            self.state.recall_tests
        )
        
        # Factor impacts
        conv_data = {
            'velocity': self.state.velocity,
            'participant_count': self.state.participant_count,
            'avg_message_length': mean([
                len(f.content) for f in self.state.facts
            ]) if self.state.facts else 50
        }
        (
            metrics.velocity_impact,
            metrics.participant_impact,
            metrics.complexity_impact
        ) = self.calculator.estimate_factors(conv_data)
        
        # Generate checkpoints
        self.state.checkpoints = self.recommender.recommend_checkpoints(
            self.state,
            self._decay_curve
        )
    
    def get_metrics(self) -> DecayMetrics:
        """
        Get current decay metrics.
        
        Returns:
            DecayMetrics object
        """
        return self.state.metrics
    
    def get_decay_curve(self) -> List[Tuple[int, float]]:
        """
        Get calculated decay curve.
        
        Returns:
            List of (window_index, recall_rate) tuples
        """
        return self._decay_curve
    
    def get_checkpoints(self) -> List[Checkpoint]:
        """
        Get recommended checkpoints.
        
        Returns:
            List of Checkpoint objects
        """
        return self.state.checkpoints
    
    def get_facts(self) -> List[Fact]:
        """
        Get extracted facts.
        
        Returns:
            List of Fact objects
        """
        return self.state.facts
    
    def generate_report(self, format_type: str = "markdown") -> str:
        """
        Generate analysis report.
        
        Args:
            format_type: "markdown", "json", or "ascii"
            
        Returns:
            Report string
        """
        if format_type == "json":
            return self.reporter.generate_json_report(self.state, self._decay_curve)
        elif format_type == "ascii":
            return self.reporter.generate_ascii_chart(self._decay_curve)
        else:
            return self.reporter.generate_markdown_report(self.state, self._decay_curve)
    
    def save_report(self, path: str, format_type: str = "markdown"):
        """
        Save report to file.
        
        Args:
            path: Output file path
            format_type: Report format
        """
        report = self.generate_report(format_type)
        Path(path).write_text(report, encoding='utf-8')
    
    def quick_analyze(
        self,
        source: str,
        recall_results: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Perform quick analysis with optional recall results.
        
        Args:
            source: Conversation source (file or JSON string)
            recall_results: Optional recall test results
            
        Returns:
            Analysis summary dictionary
        """
        self.load_conversation(source)
        
        if recall_results:
            self.submit_recall_results(recall_results)
        else:
            # Auto-generate tests and mark as "unknown"
            tests = self.generate_recall_tests()
            for test in tests:
                self.add_recall_test(
                    fact_id=test['fact_id'],
                    query=test['query'],
                    expected_answer=test['expected_answer']
                )
        
        self.run_analysis()
        
        return {
            "message_count": self.state.message_count,
            "facts_extracted": len(self.state.facts),
            "recall_rate": self.state.metrics.recall_rate,
            "decay_rate": self.state.metrics.decay_rate,
            "recency_bias": self.state.metrics.recency_bias,
            "checkpoint_count": len(self.state.checkpoints),
            "summary": self._generate_summary()
        }
    
    def _generate_summary(self) -> str:
        """Generate one-line summary."""
        m = self.state.metrics
        if m.decay_rate > 0.7:
            return "CRITICAL: Severe context decay detected"
        elif m.decay_rate > 0.5:
            return "WARNING: Significant context decay"
        elif m.decay_rate > 0.3:
            return "MODERATE: Some context loss detected"
        else:
            return "OK: Context fidelity within acceptable range"


# ============================================================================
# CLI INTERFACE
# ============================================================================

def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description='ContextDecayMeter - Measure context fidelity degradation',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s analyze chat.json
  %(prog)s analyze chat.md --format markdown
  %(prog)s extract-facts chat.json
  %(prog)s generate-tests chat.json --max 20
  %(prog)s report chat.json --output report.md

For more information: https://github.com/DonkRonk17/ContextDecayMeter
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Analyze command
    analyze_parser = subparsers.add_parser('analyze', help='Analyze conversation')
    analyze_parser.add_argument('source', help='Conversation file or JSON string')
    analyze_parser.add_argument('--format', choices=['auto', 'json', 'markdown', 'text'],
                               default='auto', help='Input format')
    analyze_parser.add_argument('--results', help='JSON file with recall test results')
    analyze_parser.add_argument('--output', '-o', help='Output file for report')
    analyze_parser.add_argument('--output-format', choices=['markdown', 'json', 'ascii'],
                               default='markdown', help='Report format')
    
    # Extract facts command
    extract_parser = subparsers.add_parser('extract-facts', help='Extract facts only')
    extract_parser.add_argument('source', help='Conversation file')
    extract_parser.add_argument('--format', choices=['auto', 'json', 'markdown', 'text'],
                               default='auto')
    extract_parser.add_argument('--output', '-o', help='Output JSON file')
    
    # Generate tests command
    tests_parser = subparsers.add_parser('generate-tests', help='Generate recall tests')
    tests_parser.add_argument('source', help='Conversation file')
    tests_parser.add_argument('--max', type=int, default=20, help='Max tests to generate')
    tests_parser.add_argument('--output', '-o', help='Output JSON file')
    
    # Report command
    report_parser = subparsers.add_parser('report', help='Generate report only')
    report_parser.add_argument('source', help='Conversation file')
    report_parser.add_argument('--format', choices=['markdown', 'json', 'ascii'],
                              default='markdown')
    report_parser.add_argument('--output', '-o', required=True, help='Output file')
    
    # Version
    parser.add_argument('--version', action='version', version='ContextDecayMeter 1.0')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 0
    
    try:
        meter = ContextDecayMeter()
        
        if args.command == 'analyze':
            # Load conversation
            msg_count = meter.load_conversation(args.source, args.format)
            print(f"[OK] Loaded {msg_count} messages")
            print(f"[OK] Extracted {len(meter.get_facts())} facts")
            
            # Load recall results if provided
            if args.results:
                with open(args.results, 'r', encoding='utf-8') as f:
                    results = json.load(f)
                    meter.submit_recall_results(results)
                print(f"[OK] Loaded {len(results)} recall results")
            
            # Run analysis
            meter.run_analysis()
            
            # Generate report
            report = meter.generate_report(args.output_format)
            
            if args.output:
                Path(args.output).write_text(report, encoding='utf-8')
                print(f"[OK] Report saved to {args.output}")
            else:
                print("\n" + report)
            
            # Print summary
            metrics = meter.get_metrics()
            print(f"\n[SUMMARY]")
            print(f"  Recall Rate: {metrics.recall_rate:.1%}")
            print(f"  Decay Rate: {metrics.decay_rate:.1%}")
            print(f"  Recency Bias: {metrics.recency_bias:+.2f}")
            print(f"  Checkpoints: {len(meter.get_checkpoints())}")
        
        elif args.command == 'extract-facts':
            meter.load_conversation(args.source, args.format)
            facts = [asdict(f) for f in meter.get_facts()]
            
            output = json.dumps(facts, indent=2, default=str)
            if args.output:
                Path(args.output).write_text(output, encoding='utf-8')
                print(f"[OK] {len(facts)} facts saved to {args.output}")
            else:
                print(output)
        
        elif args.command == 'generate-tests':
            meter.load_conversation(args.source)
            tests = meter.generate_recall_tests(args.max)
            
            output = json.dumps(tests, indent=2)
            if args.output:
                Path(args.output).write_text(output, encoding='utf-8')
                print(f"[OK] {len(tests)} tests saved to {args.output}")
            else:
                print(output)
        
        elif args.command == 'report':
            meter.load_conversation(args.source)
            meter.run_analysis()
            meter.save_report(args.output, args.format)
            print(f"[OK] Report saved to {args.output}")
        
        return 0
        
    except FileNotFoundError as e:
        print(f"[X] Error: File not found: {e}")
        return 1
    except json.JSONDecodeError as e:
        print(f"[X] Error: Invalid JSON: {e}")
        return 1
    except Exception as e:
        print(f"[X] Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
