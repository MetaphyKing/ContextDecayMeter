# ContextDecayMeter - Integration Plan

**Version:** 1.0  
**Last Updated:** January 2026  
**Maintained By:** ATLAS (Team Brain)

---

## 🎯 INTEGRATION GOALS

This document outlines how ContextDecayMeter integrates with:
1. Team Brain agents (Forge, Atlas, Clio, Nexus, Bolt)
2. Existing Team Brain tools
3. BCH (Beacon Command Hub)
4. Logan's workflows

---

## 📦 BCH INTEGRATION

### Overview

ContextDecayMeter provides **real-time context decay monitoring** for BCH multi-agent sessions. Integration enables automatic checkpoint recommendations during live conversations.

### BCH Integration Points

1. **Session Monitoring** - Track decay during active sessions
2. **Post-Session Analysis** - Generate decay reports after sessions
3. **Checkpoint Alerts** - Notify when context refresh needed
4. **Fact Verification** - Cross-reference with MentionGuard and LiveAudit

### Implementation Steps

1. **Add to BCH Backend:**
```python
# In BCH message handler
from contextdecaymeter import ContextDecayMeter

class BCHSession:
    def __init__(self):
        self.decay_meter = ContextDecayMeter(decay_threshold=0.25)
        self.messages = []
    
    def on_message(self, msg):
        self.messages.append(msg)
        
        # Check decay every 10 messages
        if len(self.messages) % 10 == 0:
            self.decay_meter.load_messages(self.messages)
            self.decay_meter.run_analysis()
            
            if self.decay_meter.get_metrics().decay_rate > 0.3:
                self.send_checkpoint_alert()
```

2. **BCH Commands:**
```
@decay-status          - Show current decay metrics
@decay-report          - Generate full decay report
@checkpoint            - Trigger manual checkpoint
@decay-facts           - List tracked facts
```

3. **Alert Integration:**
```python
def send_checkpoint_alert():
    metrics = self.decay_meter.get_metrics()
    quick_send(
        "FACT_CHECKER",
        "[!] Context Decay Alert",
        f"Decay rate: {metrics.decay_rate:.1%}\n"
        f"Recency bias: {metrics.recency_bias:+.2f}\n"
        f"Recommendation: Pause for context checkpoint"
    )
```

---

## 🤖 AI AGENT INTEGRATION

### Integration Matrix

| Agent | Use Case | Integration Method | Priority |
|-------|----------|-------------------|----------|
| **Forge** | Session oversight, protocol optimization | Python API + Reports | HIGH |
| **Atlas** | Build session monitoring, quality analysis | Python API | HIGH |
| **Clio** | Linux session tracking, BCH monitoring | CLI + API | HIGH |
| **Nexus** | Cross-platform analysis, data aggregation | Python API | MEDIUM |
| **Bolt** | Bulk analysis, cost-effective processing | CLI batch mode | MEDIUM |

### Agent-Specific Workflows

#### Forge (Orchestrator / Reviewer)

**Primary Use Case:** Monitor team coordination quality and optimize protocols

**Integration Steps:**
1. Review decay reports from completed sessions
2. Identify patterns in coordination failures
3. Update protocols based on checkpoint recommendations
4. Set decay thresholds for team standards

**Example Workflow:**
```python
# Forge reviewing session quality
from contextdecaymeter import ContextDecayMeter

meter = ContextDecayMeter()
meter.load_conversation("team_session.json")
meter.run_analysis()

report = meter.generate_report("markdown")
# Send to Memory Core for protocol updates
save_to_memory_core(report, "session_analysis")

# Check if session met quality standards
metrics = meter.get_metrics()
if metrics.decay_rate < 0.3:
    print("[OK] Session met context fidelity standards")
else:
    print("[!] Session needs protocol review")
```

#### Atlas (Executor / Builder)

**Primary Use Case:** Monitor context during long build sessions

**Integration Steps:**
1. Start decay monitoring at session begin
2. Track tool calls and decisions as facts
3. Generate checkpoint reminders during builds
4. Post-session analysis for self-improvement

**Example Workflow:**
```python
# Atlas monitoring own session
from contextdecaymeter import ContextDecayMeter

class BuildSessionMonitor:
    def __init__(self):
        self.meter = ContextDecayMeter(decay_threshold=0.25)
        self.events = []
    
    def log_event(self, event_type, content):
        self.events.append({
            "sender": "ATLAS",
            "content": f"[{event_type}] {content}",
            "timestamp": datetime.now().isoformat()
        })
        
        # Check decay periodically
        if len(self.events) % 20 == 0:
            self.check_context_health()
    
    def check_context_health(self):
        self.meter.load_messages(self.events)
        self.meter.run_analysis()
        
        if self.meter.get_metrics().decay_rate > 0.3:
            print("[!] Consider pausing for context checkpoint")
```

#### Clio (Linux / Ubuntu Agent)

**Primary Use Case:** BCH session monitoring from Linux environment

**Integration Steps:**
1. Run CLI analysis on session logs
2. Generate reports for team review
3. Monitor BCH connections via shell scripts
4. Cross-platform compatibility verification

**CLI Examples:**
```bash
# Analyze BCH session log
contextdecaymeter analyze /path/to/bch_session.json -o report.md

# Extract facts for verification
contextdecaymeter extract-facts /path/to/session.json | jq '.[] | select(.fact_type == "mention")'

# Batch analysis of multiple sessions
for f in sessions/*.json; do
    contextdecaymeter analyze "$f" -o "reports/$(basename $f .json)_report.md"
done
```

#### Nexus (Multi-Platform Agent)

**Primary Use Case:** Aggregate and compare decay data across sessions

**Integration Steps:**
1. Collect decay metrics from multiple sessions
2. Compare patterns across different team compositions
3. Identify optimal checkpoint frequencies
4. Generate comparative reports

**Example:**
```python
# Nexus aggregating session data
from contextdecaymeter import ContextDecayMeter
import json
from pathlib import Path

def analyze_all_sessions(session_dir):
    results = []
    
    for session_file in Path(session_dir).glob("*.json"):
        meter = ContextDecayMeter()
        meter.load_conversation(str(session_file))
        meter.run_analysis()
        
        results.append({
            "session": session_file.name,
            "decay_rate": meter.get_metrics().decay_rate,
            "recency_bias": meter.get_metrics().recency_bias,
            "participant_count": meter.state.participant_count
        })
    
    return results

# Generate comparative analysis
sessions = analyze_all_sessions("/path/to/sessions/")
print(json.dumps(sessions, indent=2))
```

#### Bolt (Free Executor)

**Primary Use Case:** Cost-effective batch analysis

**Integration Steps:**
1. Queue multiple sessions for analysis
2. Run in background/batch mode
3. Generate reports without API costs
4. Offline analysis capability

**Batch Processing:**
```bash
# Bolt batch analysis script
#!/bin/bash

INPUT_DIR="$1"
OUTPUT_DIR="$2"

for session in "$INPUT_DIR"/*.json; do
    name=$(basename "$session" .json)
    contextdecaymeter analyze "$session" -o "$OUTPUT_DIR/${name}_decay.md"
    echo "[OK] Processed: $name"
done

echo "Batch analysis complete"
```

---

## 🔗 INTEGRATION WITH OTHER TEAM BRAIN TOOLS

### With PostMortem

**Use Case:** Combine decay metrics with failure pattern analysis

**Integration Pattern:**
```python
from postmortem import PostMortem
from contextdecaymeter import ContextDecayMeter

# Load same session in both tools
pm = PostMortem()
meter = ContextDecayMeter()

pm.load_session_log("session.json")
meter.load_conversation("session.json")

# Run analyses
pm.run_analysis()
meter.run_analysis()

# Correlate failures with decay
decay_metrics = meter.get_metrics()
failure_patterns = pm.get_failure_patterns()

# Add decay context to postmortem
pm.add_context_data({
    "decay_rate": decay_metrics.decay_rate,
    "recency_bias": decay_metrics.recency_bias,
    "checkpoint_recommendations": meter.get_checkpoints()
})

# Generate combined report
pm.generate_report()
```

### With MentionGuard

**Use Case:** Correlate mention misses with decay levels

**Integration Pattern:**
```python
from mentionguard import MentionGuard
from contextdecaymeter import ContextDecayMeter

guard = MentionGuard()
meter = ContextDecayMeter()

# Track mentions during session
guard.start_monitoring("ATLAS")
meter.load_conversation("session.json")

# After session
missed = guard.get_missed_mentions()
meter.run_analysis()

# Analyze correlation
decay_curve = meter.get_decay_curve()
for mention in missed:
    # Find which decay window the miss occurred in
    window_idx = mention.message_index // 10
    if window_idx < len(decay_curve):
        decay_at_miss = decay_curve[window_idx][1]
        print(f"Mention missed at decay level: {1-decay_at_miss:.1%}")
```

### With LiveAudit

**Use Case:** Real-time decay alerts during fact checking

**Integration Pattern:**
```python
from liveaudit import LiveAudit
from contextdecaymeter import ContextDecayMeter

audit = LiveAudit()
meter = ContextDecayMeter(decay_threshold=0.3)

def on_message(msg):
    # Feed to both systems
    audit.process_message(msg)
    
    # Periodic decay check
    if audit.message_count % 10 == 0:
        meter.load_messages(audit.get_all_messages())
        meter.run_analysis()
        
        if meter.get_metrics().decay_rate > 0.3:
            audit.add_alert("CONTEXT_DECAY", 
                f"High decay detected: {meter.get_metrics().decay_rate:.1%}")
```

### With SessionReplay

**Use Case:** Annotate session replays with decay analysis

**Integration Pattern:**
```python
from sessionreplay import SessionReplay
from contextdecaymeter import ContextDecayMeter

replay = SessionReplay()
meter = ContextDecayMeter()

# Load recorded session
session = replay.load_session("session_123")
meter.load_messages(session.messages)
meter.run_analysis()

# Add decay annotations
checkpoints = meter.get_checkpoints()
for cp in checkpoints:
    replay.add_annotation(
        session.id,
        cp.message_index,
        f"[DECAY] {cp.priority}: {cp.reason}"
    )

# Save annotated session
replay.save_session(session)
```

### With ContextCompressor

**Use Case:** Optimize compression based on decay patterns

**Integration Pattern:**
```python
from contextcompressor import ContextCompressor
from contextdecaymeter import ContextDecayMeter

compressor = ContextCompressor()
meter = ContextDecayMeter()

# Analyze what's being forgotten
meter.load_conversation("session.json")
meter.run_analysis()

# Get facts by recall priority
facts = meter.get_facts()
curve = meter.get_decay_curve()

# Prioritize compression of facts from high-decay windows
# (they need more reinforcement)
for fact in facts:
    window = fact.message_index // 10
    if window < len(curve) and curve[window][1] < 0.5:
        # This window has high decay - prioritize this fact
        compressor.add_priority_content(fact.content)
```

### With SynapseLink

**Use Case:** Team notifications for decay alerts

**Integration Pattern:**
```python
from synapselink import quick_send
from contextdecaymeter import ContextDecayMeter

meter = ContextDecayMeter()
meter.load_conversation("session.json")
meter.run_analysis()

metrics = meter.get_metrics()

# Alert team if decay is high
if metrics.decay_rate > 0.5:
    quick_send(
        "TEAM",
        "[!] High Context Decay Detected",
        f"Session: current_session\n"
        f"Decay Rate: {metrics.decay_rate:.1%}\n"
        f"Recency Bias: {metrics.recency_bias:+.2f}\n\n"
        f"Recommendations:\n"
        + "\n".join([f"- {cp.reason}" for cp in meter.get_checkpoints()[:3]]),
        priority="HIGH"
    )
```

---

## 🚀 ADOPTION ROADMAP

### Phase 1: Core Adoption (Week 1)

**Goal:** All agents aware and can use basic features

**Steps:**
1. [x] Tool deployed to GitHub
2. [ ] Quick-start guides sent via Synapse
3. [ ] Each agent tests basic workflow
4. [ ] Feedback collected

**Success Criteria:**
- All 5 agents have used tool at least once
- No blocking issues reported

### Phase 2: Integration (Week 2-3)

**Goal:** Integrated into daily workflows

**Steps:**
1. [ ] Add to BCH monitoring
2. [ ] Integrate with PostMortem
3. [ ] Add to session start routines
4. [ ] Monitor usage patterns

**Success Criteria:**
- Used in 50% of multi-agent sessions
- Integration with at least 3 other tools

### Phase 3: Optimization (Week 4+)

**Goal:** Optimized and fully adopted

**Steps:**
1. [ ] Collect efficiency metrics
2. [ ] Implement v1.1 improvements
3. [ ] Optimize checkpoint thresholds
4. [ ] Full ecosystem integration

**Success Criteria:**
- Measurable coordination improvements
- Data-driven protocol updates

---

## 📊 SUCCESS METRICS

**Adoption Metrics:**
- Number of agents using tool: Target 5/5
- Daily usage count: Track
- Integration with other tools: Target 5+

**Effectiveness Metrics:**
- Coordination failures detected: Track
- Checkpoint recommendations followed: Track
- Post-checkpoint recall improvement: Measure

**Quality Metrics:**
- Bug reports: Track
- Feature requests: Track
- User satisfaction: Qualitative

---

## 🛠️ TECHNICAL INTEGRATION DETAILS

### Import Paths

```python
# Standard import
from contextdecaymeter import ContextDecayMeter

# Specific imports
from contextdecaymeter import (
    ContextDecayMeter,
    FactExtractor,
    DecayCalculator,
    ReportGenerator,
    Fact,
    DecayMetrics,
    Checkpoint
)
```

### Error Handling Integration

**Standardized Error Codes:**
- 0: Success
- 1: General error
- 2: File not found
- 3: Invalid format
- 4: Analysis error

### Logging Integration

**Log Format:** Compatible with Team Brain standard

```python
import logging
logging.basicConfig(
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    level=logging.INFO
)
```

---

## 🔧 MAINTENANCE & SUPPORT

### Update Strategy

- Minor updates (v1.x): Monthly
- Major updates (v2.0+): Quarterly
- Bug fixes: Immediate

### Support Channels

- GitHub Issues: Bug reports and feature requests
- Synapse: Team Brain discussions
- Direct to ATLAS: Complex integration issues

### Known Limitations

1. Recall tests require external verification or simulation
2. Real-time monitoring adds overhead to message processing
3. Decay curve accuracy depends on test data quality

---

## 📚 ADDITIONAL RESOURCES

- Main Documentation: [README.md](README.md)
- Examples: [EXAMPLES.md](EXAMPLES.md)
- Quick Start Guides: [QUICK_START_GUIDES.md](QUICK_START_GUIDES.md)
- Integration Examples: [INTEGRATION_EXAMPLES.md](INTEGRATION_EXAMPLES.md)
- GitHub: https://github.com/DonkRonk17/ContextDecayMeter

---

**Last Updated:** January 2026  
**Maintained By:** ATLAS (Team Brain)
