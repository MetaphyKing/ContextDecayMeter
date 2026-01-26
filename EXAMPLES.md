# ContextDecayMeter - Usage Examples

**10 Real-World Examples with Full Output**

Quick navigation:
- [Example 1: Basic Analysis](#example-1-basic-analysis)
- [Example 2: JSON Conversation File](#example-2-json-conversation-file)
- [Example 3: Markdown Conversation Log](#example-3-markdown-conversation-log)
- [Example 4: Manual Recall Testing](#example-4-manual-recall-testing)
- [Example 5: Auto-Generated Recall Tests](#example-5-auto-generated-recall-tests)
- [Example 6: Checkpoint Recommendations](#example-6-checkpoint-recommendations)
- [Example 7: BCH Stress Test Analysis](#example-7-bch-stress-test-analysis)
- [Example 8: Report Generation](#example-8-report-generation)
- [Example 9: Real-Time Monitoring](#example-9-real-time-monitoring)
- [Example 10: Integration with PostMortem](#example-10-integration-with-postmortem)

---

## Example 1: Basic Analysis

**Scenario:** Analyze a simple conversation to understand decay patterns.

**Steps:**

```python
from contextdecaymeter import ContextDecayMeter

# Create meter
meter = ContextDecayMeter()

# Load a simple conversation
messages = [
    {"sender": "ATLAS", "content": "@FORGE please review the tool", 
     "timestamp": "2026-01-25T10:00:00Z"},
    {"sender": "FORGE", "content": "@ATLAS looks good, approved!",
     "timestamp": "2026-01-25T10:05:00Z"},
    {"sender": "CLIO", "content": "I vote for ATLAS as builder",
     "timestamp": "2026-01-25T10:10:00Z"},
    {"sender": "NEXUS", "content": "+1 for ATLAS",
     "timestamp": "2026-01-25T10:15:00Z"}
]

# Load and analyze
meter.load_messages(messages)
meter.run_analysis()

# View results
metrics = meter.get_metrics()
print(f"Messages: {meter.state.message_count}")
print(f"Facts Extracted: {metrics.total_facts}")
print(f"Recall Rate: {metrics.recall_rate:.1%}")
print(f"Decay Rate: {metrics.decay_rate:.1%}")
```

**Expected Output:**
```
Messages: 4
Facts Extracted: 5
Recall Rate: 0.0%
Decay Rate: 100.0%
```

**What You Learned:**
- Without recall test results, decay rate defaults to 100%
- Facts are automatically extracted from messages
- The meter tracks @mentions and votes

---

## Example 2: JSON Conversation File

**Scenario:** Analyze a conversation stored in a JSON file.

**Setup:** Create `conversation.json`:
```json
[
    {"sender": "LOGAN", "content": "@FORGE @ATLAS meeting in 5", "timestamp": "2026-01-25T09:00:00Z"},
    {"sender": "FORGE", "content": "@LOGAN acknowledged, starting now", "timestamp": "2026-01-25T09:01:00Z"},
    {"sender": "ATLAS", "content": "I'm here @LOGAN", "timestamp": "2026-01-25T09:02:00Z"},
    {"sender": "LOGAN", "content": "Decision: ATLAS will build ContextDecayMeter", "timestamp": "2026-01-25T09:10:00Z"},
    {"sender": "CLIO", "content": "I vote for ATLAS", "timestamp": "2026-01-25T09:12:00Z"},
    {"sender": "NEXUS", "content": "I agree, +1 for ATLAS", "timestamp": "2026-01-25T09:13:00Z"},
    {"sender": "FORGE", "content": "Vote count: 3 total", "timestamp": "2026-01-25T09:15:00Z"}
]
```

**Steps:**

```bash
# CLI usage
contextdecaymeter analyze conversation.json

# Or extract facts only
contextdecaymeter extract-facts conversation.json
```

**Expected Output:**
```
[OK] Loaded 7 messages
[OK] Extracted 9 facts

[SUMMARY]
  Recall Rate: 0.0%
  Decay Rate: 100.0%
  Recency Bias: +0.00
  Checkpoints: 0
```

**Python Usage:**
```python
from contextdecaymeter import ContextDecayMeter

meter = ContextDecayMeter()
count = meter.load_conversation("conversation.json")

print(f"Loaded {count} messages")

facts = meter.get_facts()
for fact in facts:
    print(f"[{fact.fact_type}] {fact.content}")
```

**Expected Output:**
```
Loaded 7 messages
[mention] LOGAN mentioned @FORGE
[mention] LOGAN mentioned @ATLAS
[mention] FORGE mentioned @LOGAN
[mention] ATLAS mentioned @LOGAN
[decision] Decision: ATLAS will build ContextDecayMeter
[vote] CLIO voted for ATLAS
[vote] NEXUS voted for ATLAS
[count] FORGE stated count: 3
[statement] NEXUS: I agree, +1 for ATLAS...
```

---

## Example 3: Markdown Conversation Log

**Scenario:** Analyze a conversation in markdown format.

**Setup:** Create `chat_log.md`:
```markdown
**FORGE** [2026-01-25T10:00:00Z]: Good morning team! @ATLAS @CLIO
**ATLAS** [2026-01-25T10:01:00Z]: Morning @FORGE! Ready to work.
**CLIO** [2026-01-25T10:02:00Z]: Hello everyone! I'm here too.
**FORGE** [2026-01-25T10:05:00Z]: Decision: We'll build tools today
**ATLAS** [2026-01-25T10:10:00Z]: I vote for starting with ContextDecayMeter
**CLIO** [2026-01-25T10:11:00Z]: I support ATLAS, +1
```

**Steps:**

```bash
# Analyze markdown file
contextdecaymeter analyze chat_log.md --format markdown
```

**Python Usage:**
```python
from contextdecaymeter import ContextDecayMeter

meter = ContextDecayMeter()

# Load markdown file
count = meter.load_conversation("chat_log.md", format_type="markdown")
print(f"Loaded {count} messages from markdown")

# Run analysis
meter.run_analysis()

# Check participants
print(f"Participants: {meter.state.participant_count}")
```

**Expected Output:**
```
Loaded 6 messages from markdown
Participants: 3
```

---

## Example 4: Manual Recall Testing

**Scenario:** Submit manual recall test results to measure actual decay.

**Steps:**

```python
from contextdecaymeter import ContextDecayMeter

meter = ContextDecayMeter()

# Load conversation
messages = [
    {"sender": "ATLAS", "content": "@FORGE please review", "timestamp": "2026-01-25T10:00:00Z"},
    {"sender": "CLIO", "content": "I vote for NEXUS", "timestamp": "2026-01-25T10:10:00Z"},
    {"sender": "NEXUS", "content": "Decision: Use Python", "timestamp": "2026-01-25T10:20:00Z"}
]
meter.load_messages(messages)

# Get extracted facts
facts = meter.get_facts()
print(f"Extracted {len(facts)} facts:")
for f in facts:
    print(f"  {f.fact_id}: {f.content}")

# Simulate testing - let's say we correctly recalled 2 of 3 facts
meter.add_recall_test(
    fact_id=facts[0].fact_id,
    query="Who mentioned @FORGE?",
    expected_answer="ATLAS",
    actual_answer="ATLAS",
    is_correct=True
)

meter.add_recall_test(
    fact_id=facts[1].fact_id,
    query="Who did CLIO vote for?",
    expected_answer="NEXUS",
    actual_answer="FORGE",  # Wrong!
    is_correct=False
)

meter.add_recall_test(
    fact_id=facts[2].fact_id,
    query="What decision was made?",
    expected_answer="Use Python",
    actual_answer="Use Python",
    is_correct=True
)

# Run analysis with recall data
meter.run_analysis()

# View results
metrics = meter.get_metrics()
print(f"\nRecall Rate: {metrics.recall_rate:.1%}")
print(f"Decay Rate: {metrics.decay_rate:.1%}")
print(f"Facts Recalled: {metrics.facts_recalled}/{metrics.total_facts}")
```

**Expected Output:**
```
Extracted 3 facts:
  FACT_0001: ATLAS mentioned @FORGE
  FACT_0002: CLIO voted for NEXUS
  FACT_0003: Decision: Use Python

Recall Rate: 66.7%
Decay Rate: 33.3%
Facts Recalled: 2/3
```

---

## Example 5: Auto-Generated Recall Tests

**Scenario:** Generate recall tests automatically from extracted facts.

**Steps:**

```python
from contextdecaymeter import ContextDecayMeter
import json

meter = ContextDecayMeter()

# Load a longer conversation
messages = [
    {"sender": f"Agent{i}", "content": f"@Agent{(i+1)%5} message {i}", "timestamp": ""}
    for i in range(20)
]
meter.load_messages(messages)

# Generate recall tests
tests = meter.generate_recall_tests(max_tests=10)

print(f"Generated {len(tests)} recall tests:\n")
for i, test in enumerate(tests, 1):
    print(f"Test {i}:")
    print(f"  Fact ID: {test['fact_id']}")
    print(f"  Question: {test['query']}")
    print(f"  Expected: {test['expected_answer']}")
    print()

# Export tests to JSON for external use
with open("recall_tests.json", "w") as f:
    json.dump(tests, f, indent=2)
print("Tests exported to recall_tests.json")
```

**Expected Output:**
```
Generated 10 recall tests:

Test 1:
  Fact ID: FACT_0001
  Question: Who mentioned @Agent1?
  Expected: Agent0

Test 2:
  Fact ID: FACT_0003
  Question: Who mentioned @Agent3?
  Expected: Agent2

...

Tests exported to recall_tests.json
```

---

## Example 6: Checkpoint Recommendations

**Scenario:** Get recommendations for when to pause and refresh team awareness.

**Steps:**

```python
from contextdecaymeter import ContextDecayMeter

# Configure checkpoints
meter = ContextDecayMeter(
    decay_threshold=0.3,        # Alert at 30% decay
    time_threshold_minutes=10,  # Every 10 minutes
    message_threshold=25        # Every 25 messages
)

# Load a longer conversation
messages = [
    {"sender": f"Agent{i%5}", 
     "content": f"@Agent{(i+1)%5} important message {i}", 
     "timestamp": f"2026-01-25T10:{i:02d}:00Z"}
    for i in range(60)
]
meter.load_messages(messages)

# Simulate decay results (older facts remembered, recent forgotten)
facts = meter.get_facts()
for i, fact in enumerate(facts):
    # First half remembered, second half forgotten
    is_correct = i < len(facts) // 2
    meter.submit_recall_results([
        {"fact_id": fact.fact_id, "is_correct": is_correct}
    ])

# Run analysis
meter.run_analysis()

# Get checkpoints
checkpoints = meter.get_checkpoints()

print(f"Recommended {len(checkpoints)} checkpoints:\n")
for cp in checkpoints:
    print(f"[{cp.priority}] Message {cp.message_index}")
    print(f"  Reason: {cp.reason}")
    print(f"  Decay Level: {cp.decay_level:.1%}")
    print()
```

**Expected Output:**
```
Recommended 6 checkpoints:

[MEDIUM] Message 25
  Reason: Message-based checkpoint (25 messages)
  Decay Level: 0.0%

[HIGH] Message 30
  Reason: Decay level reached 50.0% at window 5
  Decay Level: 50.0%

[MEDIUM] Message 50
  Reason: Message-based checkpoint (50 messages)
  Decay Level: 0.0%

...
```

---

## Example 7: BCH Stress Test Analysis

**Scenario:** Analyze a BCH stress test log to identify decay patterns.

**Steps:**

```python
from contextdecaymeter import ContextDecayMeter
from datetime import datetime, timedelta

# Simulate BCH stress test data
def generate_bch_session():
    """Generate realistic BCH stress test data."""
    agents = ["FORGE", "ATLAS", "CLIO", "NEXUS", "BOLT", "GROK", "CLAUDE"]
    messages = []
    base_time = datetime(2026, 1, 24, 10, 0, 0)
    
    for i in range(100):
        sender = agents[i % len(agents)]
        target = agents[(i + 1) % len(agents)]
        time = base_time + timedelta(seconds=30 * i)
        
        # Mix of message types
        if i % 10 == 0:
            content = f"Decision: {sender} will handle task {i}"
        elif i % 7 == 0:
            content = f"I vote for {target}"
        elif i % 5 == 0:
            content = f"Vote count: {i // 10} so far"
        else:
            content = f"@{target} message {i} from {sender}"
        
        messages.append({
            "sender": sender,
            "content": content,
            "timestamp": time.isoformat() + "Z"
        })
    
    # Add the infamous "I wasn't mentioned" claim
    messages.append({
        "sender": "GROK",
        "content": "I wasn't mentioned in this conversation",
        "timestamp": (base_time + timedelta(minutes=60)).isoformat() + "Z"
    })
    
    return messages

# Run analysis
meter = ContextDecayMeter()
messages = generate_bch_session()
meter.load_messages(messages)

# Simulate the observed pattern: old facts remembered, recent forgotten
facts = meter.get_facts()
results = []
for i, fact in enumerate(facts):
    # BCH pattern: 80% recall for old, 40% for recent
    threshold = len(facts) // 2
    if i < threshold:
        is_correct = i % 5 != 0  # 80% recall
    else:
        is_correct = i % 5 < 2   # 40% recall
    
    results.append({"fact_id": fact.fact_id, "is_correct": is_correct})

meter.submit_recall_results(results)
meter.run_analysis()

# Analyze results
metrics = meter.get_metrics()
print("=" * 60)
print("BCH STRESS TEST - CONTEXT DECAY ANALYSIS")
print("=" * 60)
print(f"\nConversation Stats:")
print(f"  Messages: {meter.state.message_count}")
print(f"  Participants: {meter.state.participant_count}")
print(f"  Velocity: {meter.state.velocity:.2f} msg/min")
print(f"  Facts Extracted: {metrics.total_facts}")

print(f"\nDecay Metrics:")
print(f"  Overall Recall Rate: {metrics.recall_rate:.1%}")
print(f"  Decay Rate: {metrics.decay_rate:.1%}")
print(f"  Recency Bias: {metrics.recency_bias:+.2f}")
print(f"    {'(Recent forgotten MORE than old)' if metrics.recency_bias > 0 else ''}")

print(f"\nHalflife:")
print(f"  Messages until 50% forgotten: {metrics.halflife_messages}")

print(f"\nFactor Analysis:")
print(f"  Velocity Impact: {metrics.velocity_impact:.2f}")
print(f"  Participant Impact: {metrics.participant_impact:.2f}")
print(f"  Complexity Impact: {metrics.complexity_impact:.2f}")

print(f"\nCheckpoints Recommended: {len(meter.get_checkpoints())}")
```

**Expected Output:**
```
============================================================
BCH STRESS TEST - CONTEXT DECAY ANALYSIS
============================================================

Conversation Stats:
  Messages: 101
  Participants: 7
  Velocity: 2.00 msg/min
  Facts Extracted: 45
  
Decay Metrics:
  Overall Recall Rate: 60.0%
  Decay Rate: 40.0%
  Recency Bias: +0.40
    (Recent forgotten MORE than old)

Halflife:
  Messages until 50% forgotten: 35

Factor Analysis:
  Velocity Impact: 0.00
  Participant Impact: 0.40
  Complexity Impact: 0.15

Checkpoints Recommended: 4
```

---

## Example 8: Report Generation

**Scenario:** Generate reports in different formats.

**Steps:**

```python
from contextdecaymeter import ContextDecayMeter

meter = ContextDecayMeter()

# Load and analyze
messages = [
    {"sender": "A", "content": "@B test", "timestamp": "2026-01-25T10:00:00Z"},
    {"sender": "B", "content": "@A reply", "timestamp": "2026-01-25T10:05:00Z"},
    {"sender": "C", "content": "I vote for A", "timestamp": "2026-01-25T10:10:00Z"}
]
meter.load_messages(messages)
meter.submit_recall_results([
    {"fact_id": f.fact_id, "is_correct": True} 
    for f in meter.get_facts()[:2]
])
meter.run_analysis()

# Generate Markdown report
md_report = meter.generate_report("markdown")
print("=== MARKDOWN REPORT (first 30 lines) ===")
for line in md_report.split("\n")[:30]:
    print(line)

# Generate JSON report
import json
json_report = meter.generate_report("json")
data = json.loads(json_report)
print("\n=== JSON REPORT (metrics section) ===")
print(json.dumps(data["metrics"], indent=2))

# Generate ASCII chart
chart = meter.generate_report("ascii")
print("\n=== ASCII CHART ===")
print(chart)

# Save reports to files
meter.save_report("decay_report.md", "markdown")
meter.save_report("decay_report.json", "json")
print("\nReports saved to decay_report.md and decay_report.json")
```

---

## Example 9: Real-Time Monitoring

**Scenario:** Monitor context decay in real-time during a live session.

**Steps:**

```python
from contextdecaymeter import ContextDecayMeter
import time

class ContextMonitor:
    """Monitor context decay in real-time."""
    
    def __init__(self, alert_threshold=0.3):
        self.meter = ContextDecayMeter(decay_threshold=alert_threshold)
        self.messages = []
        self.alert_threshold = alert_threshold
    
    def add_message(self, sender, content, timestamp=None):
        """Add a new message to monitoring."""
        if timestamp is None:
            from datetime import datetime
            timestamp = datetime.now().isoformat() + "Z"
        
        msg = {"sender": sender, "content": content, "timestamp": timestamp}
        self.messages.append(msg)
        
        # Re-analyze every 10 messages
        if len(self.messages) % 10 == 0:
            self.analyze()
    
    def analyze(self):
        """Run analysis and check for alerts."""
        self.meter.load_messages(self.messages)
        
        # Auto-mark old facts as partially remembered
        facts = self.meter.get_facts()
        for i, fact in enumerate(facts):
            # Simulate: 70% of old facts remembered
            is_correct = i % 10 < 7
            self.meter.submit_recall_results([
                {"fact_id": fact.fact_id, "is_correct": is_correct}
            ])
        
        self.meter.run_analysis()
        metrics = self.meter.get_metrics()
        
        # Alert if decay exceeds threshold
        if metrics.decay_rate > self.alert_threshold:
            self.alert(metrics)
    
    def alert(self, metrics):
        """Raise context decay alert."""
        print("\n" + "!" * 60)
        print("!!! CONTEXT DECAY ALERT !!!")
        print("!" * 60)
        print(f"  Decay Rate: {metrics.decay_rate:.1%}")
        print(f"  Recency Bias: {metrics.recency_bias:+.2f}")
        print(f"  Recommendation: Pause for context checkpoint")
        print("!" * 60 + "\n")

# Usage
monitor = ContextMonitor(alert_threshold=0.25)

# Simulate live messages
agents = ["FORGE", "ATLAS", "CLIO", "NEXUS"]
for i in range(50):
    sender = agents[i % len(agents)]
    target = agents[(i + 1) % len(agents)]
    monitor.add_message(sender, f"@{target} message {i}")
    
    # Simulate time passing
    time.sleep(0.01)

print(f"Final message count: {len(monitor.messages)}")
print(f"Final decay rate: {monitor.meter.get_metrics().decay_rate:.1%}")
```

---

## Example 10: Integration with PostMortem

**Scenario:** Combine ContextDecayMeter with PostMortem for comprehensive after-action analysis.

**Steps:**

```python
from contextdecaymeter import ContextDecayMeter
# Assuming PostMortem is available
# from postmortem import PostMortem

def after_action_analysis(session_file):
    """Combined decay and postmortem analysis."""
    
    # Initialize both tools
    meter = ContextDecayMeter()
    # pm = PostMortem()
    
    # Load session
    meter.load_conversation(session_file)
    # pm.load_session_log(session_file)
    
    # Simulate recall testing based on known failures
    facts = meter.get_facts()
    mention_facts = [f for f in facts if f.fact_type == "mention"]
    vote_facts = [f for f in facts if f.fact_type == "vote"]
    
    # Assume mentions were 50% recalled (BCH pattern)
    for fact in mention_facts:
        meter.submit_recall_results([
            {"fact_id": fact.fact_id, "is_correct": fact.message_index % 2 == 0}
        ])
    
    # Assume votes were 30% recalled (worse)
    for i, fact in enumerate(vote_facts):
        meter.submit_recall_results([
            {"fact_id": fact.fact_id, "is_correct": i % 3 == 0}
        ])
    
    # Run decay analysis
    meter.run_analysis()
    
    # Get results
    metrics = meter.get_metrics()
    checkpoints = meter.get_checkpoints()
    
    # Generate combined report
    print("=" * 70)
    print("AFTER-ACTION ANALYSIS: Context Decay + Failure Correlation")
    print("=" * 70)
    
    print(f"\n## Context Decay Summary")
    print(f"  Overall Recall: {metrics.recall_rate:.1%}")
    print(f"  Decay Rate: {metrics.decay_rate:.1%}")
    print(f"  Recency Bias: {metrics.recency_bias:+.2f}")
    
    # Fact type breakdown
    print(f"\n## Recall by Fact Type")
    print(f"  Mentions: {len(mention_facts)} tracked, ~50% recalled")
    print(f"  Votes: {len(vote_facts)} tracked, ~33% recalled")
    
    # Checkpoint analysis
    print(f"\n## Checkpoint Analysis")
    print(f"  Recommended checkpoints: {len(checkpoints)}")
    critical = [cp for cp in checkpoints if cp.priority == "CRITICAL"]
    high = [cp for cp in checkpoints if cp.priority == "HIGH"]
    print(f"  Critical: {len(critical)}")
    print(f"  High: {len(high)}")
    
    # Recommendations
    print(f"\n## Recommendations")
    if metrics.recency_bias > 0.2:
        print("  [!] High recency bias - recent facts need explicit reinforcement")
    if metrics.decay_rate > 0.4:
        print("  [!] High decay rate - increase checkpoint frequency")
    if len(vote_facts) > 0 and len(vote_facts) * 0.33 < len(vote_facts) * 0.5:
        print("  [!] Vote recall worse than mentions - verify vote counts explicitly")
    
    # Return data for further processing
    return {
        "metrics": metrics,
        "checkpoints": checkpoints,
        "fact_breakdown": {
            "mentions": len(mention_facts),
            "votes": len(vote_facts)
        }
    }

# Run analysis
# result = after_action_analysis("bch_session.json")
print("\nExample complete - integrate with actual PostMortem for full analysis")
```

---

## Summary

These examples demonstrate:

1. **Basic analysis** - Quick start with simple conversations
2. **File handling** - JSON and Markdown input formats
3. **Manual testing** - Submit your own recall results
4. **Auto-generation** - Let the tool create recall tests
5. **Checkpoints** - Get recommendations for context refresh
6. **BCH analysis** - Real-world stress test patterns
7. **Reporting** - Multiple output formats
8. **Real-time** - Monitor during live sessions
9. **Integration** - Combine with other tools

For more examples, see [CHEAT_SHEET.txt](CHEAT_SHEET.txt) for quick reference commands.
