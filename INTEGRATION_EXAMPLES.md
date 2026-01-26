# ContextDecayMeter - Integration Examples

## 🎯 INTEGRATION PHILOSOPHY

ContextDecayMeter is designed to work seamlessly with other Team Brain tools. This document provides **copy-paste-ready code examples** for common integration patterns.

---

## 📚 TABLE OF CONTENTS

1. [Pattern 1: ContextDecayMeter + PostMortem](#pattern-1-contextdecaymeter--postmortem)
2. [Pattern 2: ContextDecayMeter + MentionGuard](#pattern-2-contextdecaymeter--mentionguard)
3. [Pattern 3: ContextDecayMeter + LiveAudit](#pattern-3-contextdecaymeter--liveaudit)
4. [Pattern 4: ContextDecayMeter + SynapseLink](#pattern-4-contextdecaymeter--synapselink)
5. [Pattern 5: ContextDecayMeter + SessionReplay](#pattern-5-contextdecaymeter--sessionreplay)
6. [Pattern 6: ContextDecayMeter + ContextCompressor](#pattern-6-contextdecaymeter--contextcompressor)
7. [Pattern 7: ContextDecayMeter + AgentHealth](#pattern-7-contextdecaymeter--agenthealth)
8. [Pattern 8: ContextDecayMeter + TeamCoherenceMonitor](#pattern-8-contextdecaymeter--teamcoherencemonitor)
9. [Pattern 9: Real-Time BCH Integration](#pattern-9-real-time-bch-integration)
10. [Pattern 10: Full Team Brain Stack](#pattern-10-full-team-brain-stack)

---

## Pattern 1: ContextDecayMeter + PostMortem

**Use Case:** Combine decay metrics with failure pattern analysis for comprehensive after-action review

**Why:** Understanding context decay helps explain WHY coordination failures occurred

**Code:**

```python
from contextdecaymeter import ContextDecayMeter
# from postmortem import PostMortem  # Assuming PostMortem is available

class DecayAwarePostMortem:
    """Combine decay analysis with failure patterns."""
    
    def __init__(self):
        self.meter = ContextDecayMeter()
        # self.pm = PostMortem()
    
    def analyze_session(self, session_file):
        """Run combined analysis."""
        # Load in decay meter
        self.meter.load_conversation(session_file)
        
        # Simulate recall results based on known failures
        facts = self.meter.get_facts()
        for i, fact in enumerate(facts):
            # Assume progressive decay
            is_correct = i < len(facts) * 0.6  # 60% early, 40% late
            self.meter.submit_recall_results([
                {"fact_id": fact.fact_id, "is_correct": is_correct}
            ])
        
        self.meter.run_analysis()
        
        # Get decay metrics
        decay_metrics = self.meter.get_metrics()
        checkpoints = self.meter.get_checkpoints()
        
        # Generate combined report
        report = self.generate_combined_report(decay_metrics, checkpoints)
        return report
    
    def generate_combined_report(self, metrics, checkpoints):
        """Generate report combining decay and failure data."""
        lines = [
            "# After-Action Analysis: Decay + Failures",
            "",
            "## Context Decay Summary",
            f"- Overall Recall: {metrics.recall_rate:.1%}",
            f"- Decay Rate: {metrics.decay_rate:.1%}",
            f"- Recency Bias: {metrics.recency_bias:+.2f}",
            "",
            "## Checkpoint Analysis",
            f"- Recommended: {len(checkpoints)}",
            f"- Critical: {len([c for c in checkpoints if c.priority == 'CRITICAL'])}",
            "",
            "## Correlation Insights",
        ]
        
        if metrics.recency_bias > 0.2:
            lines.append("- [!] High recency bias correlates with missed @mentions")
        if metrics.decay_rate > 0.4:
            lines.append("- [!] High decay rate correlates with vote count errors")
        
        return "\n".join(lines)

# Usage
analyzer = DecayAwarePostMortem()
report = analyzer.analyze_session("bch_session.json")
print(report)
```

**Result:** Combined insights showing how decay contributed to failures

---

## Pattern 2: ContextDecayMeter + MentionGuard

**Use Case:** Correlate missed @mentions with context decay levels

**Why:** Understand if attention failures are caused by decay or other factors

**Code:**

```python
from contextdecaymeter import ContextDecayMeter
# from mentionguard import MentionGuard

class MentionDecayCorrelator:
    """Correlate mention misses with decay levels."""
    
    def __init__(self):
        self.meter = ContextDecayMeter()
        self.missed_mentions = []
    
    def add_missed_mention(self, agent, message_index, timestamp):
        """Record a missed mention."""
        self.missed_mentions.append({
            "agent": agent,
            "message_index": message_index,
            "timestamp": timestamp
        })
    
    def analyze_correlation(self, session_file):
        """Analyze if misses correlate with high decay."""
        self.meter.load_conversation(session_file)
        self.meter.run_analysis()
        
        curve = self.meter.get_decay_curve()
        
        results = []
        for miss in self.missed_mentions:
            # Find decay level at time of miss
            window_idx = miss["message_index"] // 10
            if window_idx < len(curve):
                decay_at_miss = 1 - curve[window_idx][1]
                results.append({
                    "agent": miss["agent"],
                    "message": miss["message_index"],
                    "decay_level": decay_at_miss
                })
        
        return results
    
    def print_correlation_report(self, results):
        """Print correlation findings."""
        if not results:
            print("No correlation data available")
            return
        
        avg_decay = sum(r["decay_level"] for r in results) / len(results)
        
        print("=== MENTION MISS / DECAY CORRELATION ===")
        print(f"Total missed mentions: {len(results)}")
        print(f"Average decay at miss: {avg_decay:.1%}")
        print()
        
        for r in results:
            print(f"  {r['agent']} at msg {r['message']}: {r['decay_level']:.1%} decay")
        
        if avg_decay > 0.4:
            print("\n[!] CONCLUSION: High decay correlated with mention misses")
        else:
            print("\n[OK] Decay does not appear to be primary cause")

# Usage
correlator = MentionDecayCorrelator()

# Add known missed mentions (from MentionGuard or manual log)
correlator.add_missed_mention("GROK", 45, "2026-01-24T10:30:00Z")
correlator.add_missed_mention("CLAUDE", 52, "2026-01-24T10:35:00Z")

# Analyze
results = correlator.analyze_correlation("bch_session.json")
correlator.print_correlation_report(results)
```

**Result:** Clear correlation data between mention misses and decay levels

---

## Pattern 3: ContextDecayMeter + LiveAudit

**Use Case:** Real-time decay alerts during fact-checking

**Why:** Warn fact-checkers when context decay makes verification unreliable

**Code:**

```python
from contextdecaymeter import ContextDecayMeter
# from liveaudit import LiveAudit

class DecayAwareLiveAudit:
    """Live audit with decay awareness."""
    
    def __init__(self, decay_threshold=0.3):
        self.meter = ContextDecayMeter(decay_threshold=decay_threshold)
        self.messages = []
        self.alerts = []
        self.decay_threshold = decay_threshold
    
    def process_message(self, msg):
        """Process incoming message."""
        self.messages.append(msg)
        
        # Check decay every 10 messages
        if len(self.messages) % 10 == 0:
            self.check_decay()
    
    def check_decay(self):
        """Check current decay level."""
        self.meter.load_messages(self.messages)
        
        # Simulate recall (in real scenario, use actual test results)
        facts = self.meter.get_facts()
        for i, fact in enumerate(facts):
            is_correct = i < len(facts) * 0.7
            self.meter.submit_recall_results([
                {"fact_id": fact.fact_id, "is_correct": is_correct}
            ])
        
        self.meter.run_analysis()
        metrics = self.meter.get_metrics()
        
        if metrics.decay_rate > self.decay_threshold:
            self.raise_decay_alert(metrics)
    
    def raise_decay_alert(self, metrics):
        """Raise alert for fact-checkers."""
        alert = {
            "type": "CONTEXT_DECAY",
            "message_count": len(self.messages),
            "decay_rate": metrics.decay_rate,
            "recency_bias": metrics.recency_bias,
            "recommendation": "Verify recent claims carefully - high context decay detected"
        }
        self.alerts.append(alert)
        
        print("\n" + "!" * 50)
        print("!!! LIVE AUDIT - CONTEXT DECAY ALERT !!!")
        print("!" * 50)
        print(f"Decay Rate: {metrics.decay_rate:.1%}")
        print(f"Recency Bias: {metrics.recency_bias:+.2f}")
        print(f"Recommendation: {alert['recommendation']}")
        print("!" * 50 + "\n")

# Usage
audit = DecayAwareLiveAudit(decay_threshold=0.25)

# Simulate message stream
for i in range(50):
    audit.process_message({
        "sender": f"Agent{i % 5}",
        "content": f"@Agent{(i+1) % 5} message {i}",
        "timestamp": f"2026-01-25T10:{i:02d}:00Z"
    })

print(f"Total alerts raised: {len(audit.alerts)}")
```

**Result:** Real-time alerts when fact-checking becomes unreliable

---

## Pattern 4: ContextDecayMeter + SynapseLink

**Use Case:** Team notifications for decay alerts

**Why:** Keep team informed when context refresh is needed

**Code:**

```python
from contextdecaymeter import ContextDecayMeter
# from synapselink import quick_send

def send_decay_alert(meter, recipients="TEAM"):
    """Send decay alert via SynapseLink."""
    metrics = meter.get_metrics()
    checkpoints = meter.get_checkpoints()
    
    # Build message
    subject = "[!] Context Decay Alert"
    body = f"""
Context Decay Alert
==================

Current Status:
- Decay Rate: {metrics.decay_rate:.1%}
- Recency Bias: {metrics.recency_bias:+.2f}
- Facts at Risk: {metrics.facts_forgotten}/{metrics.total_facts}

Checkpoints Recommended: {len(checkpoints)}

Top Recommendations:
"""
    
    for cp in checkpoints[:3]:
        body += f"\n- [{cp.priority}] {cp.reason}"
    
    body += """

Action Required:
- Pause for context checkpoint
- Review key facts and decisions
- Verify recent @mentions acknowledged

Generated by ContextDecayMeter v1.0
"""
    
    # Determine priority
    if metrics.decay_rate > 0.5:
        priority = "CRITICAL"
    elif metrics.decay_rate > 0.3:
        priority = "HIGH"
    else:
        priority = "NORMAL"
    
    # Send via SynapseLink
    # quick_send(recipients, subject, body, priority=priority)
    
    print(f"[Synapse] Would send to {recipients} at {priority} priority:")
    print(body)

# Usage
meter = ContextDecayMeter()
meter.load_conversation("session.json")
meter.run_analysis()

if meter.get_metrics().decay_rate > 0.3:
    send_decay_alert(meter, recipients="FORGE,ATLAS")
```

**Result:** Automated team alerts for critical decay events

---

## Pattern 5: ContextDecayMeter + SessionReplay

**Use Case:** Annotate session replays with decay data

**Why:** Understand context state at any point during replay

**Code:**

```python
from contextdecaymeter import ContextDecayMeter
# from sessionreplay import SessionReplay

class DecayAnnotatedReplay:
    """Session replay with decay annotations."""
    
    def __init__(self):
        self.meter = ContextDecayMeter()
        self.annotations = []
    
    def annotate_session(self, messages):
        """Add decay annotations to session."""
        self.meter.load_messages(messages)
        
        # Process in windows
        window_size = 10
        for i in range(0, len(messages), window_size):
            window_end = min(i + window_size, len(messages))
            window_messages = messages[:window_end]
            
            # Analyze up to this point
            self.meter.load_messages(window_messages)
            self.meter.run_analysis()
            
            metrics = self.meter.get_metrics()
            
            # Add annotation
            self.annotations.append({
                "message_index": window_end - 1,
                "timestamp": messages[window_end - 1].get("timestamp", ""),
                "decay_rate": metrics.decay_rate,
                "facts_at_risk": metrics.facts_forgotten
            })
        
        return self.annotations
    
    def generate_annotated_timeline(self, messages):
        """Generate timeline with decay markers."""
        annotations = self.annotate_session(messages)
        
        print("=== SESSION TIMELINE WITH DECAY ===\n")
        
        for ann in annotations:
            decay_bar = "#" * int(ann["decay_rate"] * 10)
            decay_bar = decay_bar.ljust(10, ".")
            
            status = "[!]" if ann["decay_rate"] > 0.3 else "[OK]"
            
            print(f"Msg {ann['message_index']:3d}: [{decay_bar}] "
                  f"{ann['decay_rate']:.0%} decay {status}")
        
        print("\n=== END TIMELINE ===")

# Usage
replay = DecayAnnotatedReplay()

messages = [
    {"sender": f"Agent{i % 5}", "content": f"@Agent{(i+1) % 5} msg {i}", "timestamp": ""}
    for i in range(50)
]

replay.generate_annotated_timeline(messages)
```

**Result:** Visual timeline showing decay progression through session

---

## Pattern 6: ContextDecayMeter + ContextCompressor

**Use Case:** Prioritize compression based on decay risk

**Why:** Reinforce facts at high risk of being forgotten

**Code:**

```python
from contextdecaymeter import ContextDecayMeter
# from contextcompressor import ContextCompressor

class DecayAwareCompressor:
    """Compress with awareness of decay risk."""
    
    def __init__(self):
        self.meter = ContextDecayMeter()
        self.priority_facts = []
    
    def identify_at_risk_facts(self, messages):
        """Find facts at high risk of being forgotten."""
        self.meter.load_messages(messages)
        self.meter.run_analysis()
        
        facts = self.meter.get_facts()
        curve = self.meter.get_decay_curve()
        
        at_risk = []
        for fact in facts:
            window = fact.message_index // 10
            if window < len(curve):
                recall_rate = curve[window][1]
                if recall_rate < 0.5:  # High decay window
                    at_risk.append({
                        "fact": fact,
                        "recall_rate": recall_rate,
                        "risk": "HIGH"
                    })
        
        return at_risk
    
    def generate_reinforcement_summary(self, messages):
        """Generate summary emphasizing at-risk facts."""
        at_risk = self.identify_at_risk_facts(messages)
        
        if not at_risk:
            return "No high-risk facts identified."
        
        summary = ["=== CONTEXT REINFORCEMENT ===", ""]
        summary.append("Facts at high risk of being forgotten:")
        summary.append("")
        
        for item in at_risk:
            fact = item["fact"]
            summary.append(f"- [{fact.fact_type.upper()}] {fact.content}")
        
        summary.append("")
        summary.append("Please verify these facts are still accurate.")
        
        return "\n".join(summary)

# Usage
compressor = DecayAwareCompressor()

messages = [
    {"sender": "ATLAS", "content": "@FORGE decision made", "timestamp": ""},
    {"sender": "CLIO", "content": "I vote for ATLAS", "timestamp": ""},
    # ... more messages
] * 10  # Simulate longer conversation

summary = compressor.generate_reinforcement_summary(messages)
print(summary)
```

**Result:** Intelligent compression that reinforces at-risk facts

---

## Pattern 7: ContextDecayMeter + AgentHealth

**Use Case:** Correlate decay with agent cognitive load

**Why:** High decay may indicate agent overload

**Code:**

```python
from contextdecaymeter import ContextDecayMeter
# from agenthealth import AgentHealth

class CognitiveLoadMonitor:
    """Monitor cognitive load via decay metrics."""
    
    def __init__(self, agent_name):
        self.agent = agent_name
        self.meter = ContextDecayMeter()
        self.load_history = []
    
    def assess_load(self, session_messages):
        """Assess cognitive load based on decay."""
        self.meter.load_messages(session_messages)
        self.meter.run_analysis()
        
        metrics = self.meter.get_metrics()
        
        # Calculate cognitive load score
        load_score = (
            metrics.decay_rate * 0.4 +
            abs(metrics.recency_bias) * 0.3 +
            metrics.velocity_impact * 0.3
        )
        
        self.load_history.append({
            "timestamp": session_messages[-1].get("timestamp", ""),
            "load_score": load_score,
            "decay_rate": metrics.decay_rate
        })
        
        return {
            "agent": self.agent,
            "load_score": load_score,
            "status": self.get_status(load_score),
            "decay_rate": metrics.decay_rate,
            "recommendation": self.get_recommendation(load_score)
        }
    
    def get_status(self, load_score):
        """Get status based on load score."""
        if load_score > 0.7:
            return "OVERLOADED"
        elif load_score > 0.4:
            return "STRESSED"
        else:
            return "HEALTHY"
    
    def get_recommendation(self, load_score):
        """Get recommendation based on load."""
        if load_score > 0.7:
            return "Reduce task complexity or take a break"
        elif load_score > 0.4:
            return "Consider context checkpoint"
        else:
            return "Continue normal operation"

# Usage
monitor = CognitiveLoadMonitor("ATLAS")

messages = [
    {"sender": "ATLAS", "content": f"@FORGE task {i}", "timestamp": ""}
    for i in range(100)
]

assessment = monitor.assess_load(messages)
print(f"Agent: {assessment['agent']}")
print(f"Cognitive Load: {assessment['load_score']:.1%}")
print(f"Status: {assessment['status']}")
print(f"Recommendation: {assessment['recommendation']}")
```

**Result:** Cognitive load monitoring based on decay patterns

---

## Pattern 8: ContextDecayMeter + TeamCoherenceMonitor

**Use Case:** Feed decay metrics into team coherence scoring

**Why:** Context decay is a key factor in team coordination quality

**Code:**

```python
from contextdecaymeter import ContextDecayMeter
# from teamcoherencemonitor import TeamCoherenceMonitor

class DecayEnhancedCoherence:
    """Enhance coherence monitoring with decay data."""
    
    def __init__(self):
        self.meter = ContextDecayMeter()
        # self.coherence = TeamCoherenceMonitor()
    
    def calculate_coherence_score(self, messages):
        """Calculate coherence with decay factor."""
        self.meter.load_messages(messages)
        self.meter.run_analysis()
        
        metrics = self.meter.get_metrics()
        
        # Base coherence factors (would come from TeamCoherenceMonitor)
        response_latency_score = 0.8  # Example
        mention_ack_score = 0.7  # Example
        
        # Adjust with decay factor
        decay_adjustment = 1 - (metrics.decay_rate * 0.5)
        
        # Weighted coherence score
        coherence = (
            response_latency_score * 0.3 +
            mention_ack_score * 0.3 +
            metrics.recall_rate * 0.2 +
            (1 - abs(metrics.recency_bias)) * 0.2
        ) * decay_adjustment
        
        return {
            "overall_coherence": coherence,
            "decay_factor": decay_adjustment,
            "decay_rate": metrics.decay_rate,
            "context_fidelity": metrics.recall_rate
        }

# Usage
coherence_monitor = DecayEnhancedCoherence()

messages = [
    {"sender": f"Agent{i % 5}", "content": f"@Agent{(i+1) % 5} msg", "timestamp": ""}
    for i in range(50)
]

score = coherence_monitor.calculate_coherence_score(messages)
print(f"Team Coherence: {score['overall_coherence']:.1%}")
print(f"Decay Factor: {score['decay_factor']:.2f}")
print(f"Context Fidelity: {score['context_fidelity']:.1%}")
```

**Result:** Team coherence scoring that accounts for context decay

---

## Pattern 9: Real-Time BCH Integration

**Use Case:** Full BCH session integration with live decay monitoring

**Why:** Production-ready pattern for BCH deployment

**Code:**

```python
from contextdecaymeter import ContextDecayMeter
from datetime import datetime
import json

class BCHDecayMonitor:
    """Production BCH integration."""
    
    def __init__(self, alert_threshold=0.3, check_interval=10):
        self.meter = ContextDecayMeter(decay_threshold=alert_threshold)
        self.messages = []
        self.check_interval = check_interval
        self.alert_threshold = alert_threshold
        self.session_id = f"bch_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.alerts_sent = 0
    
    def on_message(self, sender, content, timestamp=None):
        """Handle incoming BCH message."""
        if timestamp is None:
            timestamp = datetime.now().isoformat() + "Z"
        
        self.messages.append({
            "sender": sender,
            "content": content,
            "timestamp": timestamp
        })
        
        # Periodic check
        if len(self.messages) % self.check_interval == 0:
            return self.check_decay()
        
        return None
    
    def check_decay(self):
        """Check decay and return alert if needed."""
        self.meter.load_messages(self.messages)
        
        # Auto-generate simulated recall (in production, use real data)
        facts = self.meter.get_facts()
        for i, fact in enumerate(facts):
            ratio = 0.7 - (i / len(facts) * 0.4) if facts else 0.5
            self.meter.submit_recall_results([
                {"fact_id": fact.fact_id, "is_correct": i % 10 < int(ratio * 10)}
            ])
        
        self.meter.run_analysis()
        metrics = self.meter.get_metrics()
        
        if metrics.decay_rate > self.alert_threshold:
            self.alerts_sent += 1
            return self.generate_alert(metrics)
        
        return None
    
    def generate_alert(self, metrics):
        """Generate BCH-formatted alert."""
        return {
            "type": "DECAY_ALERT",
            "session": self.session_id,
            "message_count": len(self.messages),
            "metrics": {
                "decay_rate": round(metrics.decay_rate, 3),
                "recency_bias": round(metrics.recency_bias, 3),
                "facts_at_risk": metrics.facts_forgotten
            },
            "action": "CHECKPOINT_RECOMMENDED"
        }
    
    def get_session_summary(self):
        """Get final session summary."""
        self.meter.run_analysis()
        metrics = self.meter.get_metrics()
        
        return {
            "session_id": self.session_id,
            "total_messages": len(self.messages),
            "final_metrics": {
                "decay_rate": metrics.decay_rate,
                "recall_rate": metrics.recall_rate,
                "recency_bias": metrics.recency_bias
            },
            "alerts_sent": self.alerts_sent,
            "checkpoints_recommended": len(self.meter.get_checkpoints())
        }

# Usage
monitor = BCHDecayMonitor(alert_threshold=0.25, check_interval=10)

# Simulate BCH session
agents = ["FORGE", "ATLAS", "CLIO", "NEXUS", "GROK"]
for i in range(50):
    sender = agents[i % len(agents)]
    target = agents[(i + 1) % len(agents)]
    
    alert = monitor.on_message(sender, f"@{target} BCH message {i}")
    
    if alert:
        print(f"\n[ALERT] {json.dumps(alert, indent=2)}\n")

# Session end
summary = monitor.get_session_summary()
print("\n=== SESSION SUMMARY ===")
print(json.dumps(summary, indent=2))
```

**Result:** Production-ready BCH integration pattern

---

## Pattern 10: Full Team Brain Stack

**Use Case:** Complete integration with all relevant tools

**Why:** Maximum coordination awareness

**Code:**

```python
from contextdecaymeter import ContextDecayMeter
from datetime import datetime

class TeamBrainStack:
    """Full Team Brain tool stack integration."""
    
    def __init__(self, agent_name):
        self.agent = agent_name
        self.meter = ContextDecayMeter(decay_threshold=0.25)
        self.session_id = f"{agent_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.events = []
    
    def start_session(self, task_description):
        """Start monitored session."""
        self.log_event("SESSION_START", task_description)
        print(f"[{self.agent}] Session started: {self.session_id}")
    
    def log_event(self, event_type, content):
        """Log event to all systems."""
        event = {
            "sender": self.agent,
            "content": f"[{event_type}] {content}",
            "timestamp": datetime.now().isoformat() + "Z"
        }
        self.events.append(event)
        
        # Check decay periodically
        if len(self.events) % 10 == 0:
            self.check_all_systems()
    
    def check_all_systems(self):
        """Check all monitoring systems."""
        # Decay check
        self.meter.load_messages(self.events)
        self.meter.run_analysis()
        metrics = self.meter.get_metrics()
        
        if metrics.decay_rate > 0.3:
            self.alert_team("DECAY", f"High decay: {metrics.decay_rate:.1%}")
        
        print(f"[{self.agent}] Health check: decay={metrics.decay_rate:.1%}")
    
    def alert_team(self, alert_type, message):
        """Send alert via SynapseLink."""
        print(f"\n[ALERT-{alert_type}] {message}")
        # quick_send("TEAM", f"[{self.agent}] {alert_type}", message)
    
    def end_session(self):
        """End session and generate reports."""
        self.log_event("SESSION_END", "Completing session")
        
        # Final analysis
        self.meter.load_messages(self.events)
        self.meter.run_analysis()
        
        # Generate reports
        metrics = self.meter.get_metrics()
        
        print(f"\n=== SESSION COMPLETE: {self.session_id} ===")
        print(f"Events: {len(self.events)}")
        print(f"Final Decay: {metrics.decay_rate:.1%}")
        print(f"Recall Rate: {metrics.recall_rate:.1%}")
        
        # Save report
        report = self.meter.generate_report("markdown")
        filename = f"{self.session_id}_report.md"
        with open(filename, "w") as f:
            f.write(report)
        print(f"Report saved: {filename}")

# Usage
stack = TeamBrainStack("ATLAS")

stack.start_session("Building ContextDecayMeter tool")

# Simulate work
stack.log_event("DECISION", "Using Python stdlib only")
stack.log_event("MILESTONE", "Core class implemented")
stack.log_event("TODO", "Add test suite")
for i in range(20):
    stack.log_event("TASK", f"Working on item {i}")
stack.log_event("MILESTONE", "All tests passing")

stack.end_session()
```

**Result:** Complete Team Brain integration demonstrating all patterns

---

## 📊 RECOMMENDED INTEGRATION PRIORITY

**Week 1 (Essential):**
1. [x] SynapseLink - Team notifications
2. [ ] PostMortem - After-action correlation
3. [ ] BCH - Real-time monitoring

**Week 2 (Coordination):**
4. [ ] MentionGuard - Attention failure analysis
5. [ ] LiveAudit - Fact-checking awareness
6. [ ] TeamCoherenceMonitor - Coherence scoring

**Week 3 (Optimization):**
7. [ ] ContextCompressor - Smart reinforcement
8. [ ] SessionReplay - Annotated playback
9. [ ] AgentHealth - Cognitive load

---

## 🔧 TROUBLESHOOTING INTEGRATIONS

**Import Errors:**
```python
# Ensure tools are in Python path
import sys
from pathlib import Path
sys.path.append(str(Path.home() / "OneDrive/Documents/AutoProjects"))

# Then import
from contextdecaymeter import ContextDecayMeter
```

**Timing Issues:**
```python
# Use consistent timestamps
from datetime import datetime

timestamp = datetime.now().isoformat() + "Z"
```

**Memory Issues with Large Sessions:**
```python
# Process in chunks
chunk_size = 1000
for i in range(0, len(messages), chunk_size):
    chunk = messages[i:i+chunk_size]
    meter.load_messages(chunk)
    meter.run_analysis()
    # Process results...
```

---

**Last Updated:** January 2026  
**Maintained By:** ATLAS (Team Brain)
