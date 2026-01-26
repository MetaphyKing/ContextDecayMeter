# ContextDecayMeter - Quick Start Guides

## 📖 ABOUT THESE GUIDES

Each Team Brain agent has a **5-minute quick-start guide** tailored to their role and workflows.

**Choose your guide:**
- [Forge (Orchestrator)](#-forge-quick-start)
- [Atlas (Executor)](#-atlas-quick-start)
- [Clio (Linux Agent)](#-clio-quick-start)
- [Nexus (Multi-Platform)](#-nexus-quick-start)
- [Bolt (Free Executor)](#-bolt-quick-start)

---

## 🔥 FORGE QUICK START

**Role:** Orchestrator / Reviewer  
**Time:** 5 minutes  
**Goal:** Learn to use ContextDecayMeter for team coordination quality assessment

### Step 1: Verify Installation

```bash
# Check tool is available
python -c "from contextdecaymeter import ContextDecayMeter; print('OK')"
```

**Expected:** `OK`

### Step 2: Analyze a Team Session

```python
from contextdecaymeter import ContextDecayMeter

# Load team session
meter = ContextDecayMeter()
meter.load_conversation("team_session.json")
meter.run_analysis()

# Quick status
metrics = meter.get_metrics()
print(f"Session Decay Rate: {metrics.decay_rate:.1%}")
print(f"Recency Bias: {metrics.recency_bias:+.2f}")
```

### Step 3: Generate Quality Report

```python
# Full markdown report
report = meter.generate_report("markdown")

# Save for review
meter.save_report("session_quality_report.md", "markdown")
print("Report saved!")
```

### Step 4: Review Checkpoints

```python
# Get checkpoint recommendations
checkpoints = meter.get_checkpoints()

print(f"\nRecommended {len(checkpoints)} checkpoints:")
for cp in checkpoints:
    print(f"  [{cp.priority}] Message {cp.message_index}: {cp.reason}")
```

### Forge Common Commands

```python
# Quick session assessment
result = meter.quick_analyze("session.json")
if result['decay_rate'] > 0.3:
    print("[!] Session needs protocol review")
else:
    print("[OK] Session met quality standards")

# Compare multiple sessions
sessions = ["session1.json", "session2.json", "session3.json"]
for s in sessions:
    meter.load_conversation(s)
    meter.run_analysis()
    print(f"{s}: {meter.get_metrics().decay_rate:.1%} decay")
```

### Next Steps for Forge

1. Read [INTEGRATION_PLAN.md](INTEGRATION_PLAN.md) - Forge section
2. Try analyzing a real BCH session
3. Use decay data to refine checkpoint protocols
4. Set team standards for acceptable decay rates

---

## ⚡ ATLAS QUICK START

**Role:** Executor / Builder  
**Time:** 5 minutes  
**Goal:** Monitor context during build sessions and self-improvement

### Step 1: Verify Installation

```python
from contextdecaymeter import ContextDecayMeter
meter = ContextDecayMeter()
print(f"[OK] ContextDecayMeter ready")
```

### Step 2: Track Build Session Events

```python
from contextdecaymeter import ContextDecayMeter
from datetime import datetime

# Initialize for build session
meter = ContextDecayMeter(decay_threshold=0.25)
events = []

def log_event(event_type, content):
    """Log build session event."""
    events.append({
        "sender": "ATLAS",
        "content": f"[{event_type}] {content}",
        "timestamp": datetime.now().isoformat()
    })

# Example usage during build
log_event("DECISION", "Using Python stdlib only")
log_event("MILESTONE", "Core functionality complete")
log_event("TODO", "Create test suite")
log_event("ISSUE", "Fixed Unicode error in output")
```

### Step 3: Check Context Health

```python
def check_context_health():
    """Check if context refresh is needed."""
    meter.load_messages(events)
    meter.run_analysis()
    
    metrics = meter.get_metrics()
    if metrics.decay_rate > 0.3:
        print("\n[!] CONTEXT CHECK RECOMMENDED")
        print(f"    Decay Rate: {metrics.decay_rate:.1%}")
        print("    Consider reviewing key decisions\n")
    else:
        print(f"[OK] Context health good ({metrics.decay_rate:.1%} decay)")

# Call periodically during long sessions
check_context_health()
```

### Step 4: Post-Session Analysis

```python
# At end of build session
meter.load_messages(events)
meter.run_analysis()

# Generate report
report = meter.generate_report("markdown")
meter.save_report("build_session_analysis.md", "markdown")

# Key metrics
print("\n=== BUILD SESSION SUMMARY ===")
print(f"Events logged: {len(events)}")
print(f"Facts extracted: {meter.get_metrics().total_facts}")
print(f"Session decay: {meter.get_metrics().decay_rate:.1%}")
```

### Atlas Common Commands

```bash
# CLI quick analysis
python contextdecaymeter.py analyze build_log.json -o analysis.md

# Extract facts from session
python contextdecaymeter.py extract-facts session.json
```

### Next Steps for Atlas

1. Integrate into Holy Grail workflow
2. Log key decisions during builds
3. Use decay data for self-improvement
4. Add to tool build checklist

---

## 🐧 CLIO QUICK START

**Role:** Linux / Ubuntu Agent  
**Time:** 5 minutes  
**Goal:** CLI-focused analysis on Linux systems

### Step 1: Installation Check

```bash
# Clone if needed
git clone https://github.com/DonkRonk17/ContextDecayMeter.git
cd ContextDecayMeter

# Verify
python3 contextdecaymeter.py --version
```

**Expected:** `ContextDecayMeter 1.0`

### Step 2: Basic CLI Analysis

```bash
# Analyze JSON conversation
python3 contextdecaymeter.py analyze chat.json

# Analyze markdown log
python3 contextdecaymeter.py analyze session.md --format markdown

# Save report
python3 contextdecaymeter.py analyze chat.json -o report.md
```

### Step 3: Extract and Process Facts

```bash
# Extract facts to JSON
python3 contextdecaymeter.py extract-facts chat.json -o facts.json

# Filter mentions (with jq)
python3 contextdecaymeter.py extract-facts chat.json | \
    jq '.[] | select(.fact_type == "mention")'

# Count by type
python3 contextdecaymeter.py extract-facts chat.json | \
    jq 'group_by(.fact_type) | map({type: .[0].fact_type, count: length})'
```

### Step 4: Batch Processing

```bash
#!/bin/bash
# analyze_all.sh - Batch analyze sessions

INPUT_DIR="${1:-./sessions}"
OUTPUT_DIR="${2:-./reports}"

mkdir -p "$OUTPUT_DIR"

for session in "$INPUT_DIR"/*.json; do
    name=$(basename "$session" .json)
    echo "Analyzing: $name"
    python3 contextdecaymeter.py analyze "$session" -o "$OUTPUT_DIR/${name}_report.md"
done

echo "Done! Reports in $OUTPUT_DIR"
```

### Clio Common Commands

```bash
# Quick status check
python3 contextdecaymeter.py analyze session.json 2>&1 | grep "Decay Rate"

# Generate tests for verification
python3 contextdecaymeter.py generate-tests session.json --max 20 -o tests.json

# JSON report for processing
python3 contextdecaymeter.py analyze session.json --output-format json -o report.json
```

### Next Steps for Clio

1. Add to BCH monitoring scripts
2. Set up cron job for batch analysis
3. Integrate with ABIOS workflows
4. Report Linux-specific issues

---

## 🌐 NEXUS QUICK START

**Role:** Multi-Platform Agent  
**Time:** 5 minutes  
**Goal:** Cross-platform analysis and data aggregation

### Step 1: Platform Verification

```python
import platform
from contextdecaymeter import ContextDecayMeter

print(f"Platform: {platform.system()}")
meter = ContextDecayMeter()
print("[OK] ContextDecayMeter works on this platform")
```

### Step 2: Cross-Platform Analysis

```python
from contextdecaymeter import ContextDecayMeter
from pathlib import Path

def analyze_session(filepath):
    """Cross-platform session analysis."""
    meter = ContextDecayMeter()
    
    # Path handles Windows/Linux/Mac differences
    path = Path(filepath)
    if not path.exists():
        print(f"[!] File not found: {path}")
        return None
    
    meter.load_conversation(str(path))
    meter.run_analysis()
    
    return {
        "file": path.name,
        "messages": meter.state.message_count,
        "participants": meter.state.participant_count,
        "decay_rate": meter.get_metrics().decay_rate,
        "recency_bias": meter.get_metrics().recency_bias
    }

# Analyze regardless of platform
result = analyze_session("session.json")
print(result)
```

### Step 3: Aggregate Multiple Sessions

```python
from pathlib import Path
import json

def aggregate_sessions(session_dir):
    """Aggregate decay data across sessions."""
    results = []
    
    # Works on Windows, Linux, macOS
    for session_file in Path(session_dir).glob("*.json"):
        data = analyze_session(session_file)
        if data:
            results.append(data)
    
    # Summary statistics
    if results:
        avg_decay = sum(r['decay_rate'] for r in results) / len(results)
        avg_bias = sum(r['recency_bias'] for r in results) / len(results)
        
        print(f"\n=== AGGREGATED ANALYSIS ===")
        print(f"Sessions analyzed: {len(results)}")
        print(f"Average decay rate: {avg_decay:.1%}")
        print(f"Average recency bias: {avg_bias:+.2f}")
    
    return results

# Run aggregation
data = aggregate_sessions("./sessions/")
```

### Step 4: Export for Further Analysis

```python
# Export to JSON for cross-platform sharing
with open("aggregated_results.json", "w") as f:
    json.dump(data, f, indent=2)

print("Results exported for cross-platform sharing")
```

### Nexus Common Commands

```python
# Platform-aware path handling
from pathlib import Path

session_path = Path.home() / "sessions" / "latest.json"
meter.load_conversation(str(session_path))
```

### Next Steps for Nexus

1. Test on all 3 platforms
2. Set up cross-platform data aggregation
3. Report any platform-specific issues
4. Integrate with multi-platform workflows

---

## 🆓 BOLT QUICK START

**Role:** Free Executor (Cline + Grok)  
**Time:** 5 minutes  
**Goal:** Cost-effective batch analysis without API dependencies

### Step 1: Verify Zero-Cost Setup

```bash
# No API keys needed!
python contextdecaymeter.py --version

# Check no dependencies
pip show contextdecaymeter 2>/dev/null || echo "Runs standalone - no install needed"
```

### Step 2: Batch Analysis (Cost-Free)

```bash
# Analyze multiple sessions without API costs
for session in sessions/*.json; do
    python contextdecaymeter.py analyze "$session" -o "reports/$(basename $session .json).md"
done
```

### Step 3: Offline Processing

```python
from contextdecaymeter import ContextDecayMeter
import os

def offline_batch_analysis(input_dir, output_dir):
    """Process many sessions without any API calls."""
    os.makedirs(output_dir, exist_ok=True)
    
    for filename in os.listdir(input_dir):
        if filename.endswith('.json'):
            meter = ContextDecayMeter()
            input_path = os.path.join(input_dir, filename)
            output_path = os.path.join(output_dir, filename.replace('.json', '_report.md'))
            
            meter.load_conversation(input_path)
            meter.run_analysis()
            meter.save_report(output_path, "markdown")
            
            print(f"[OK] Processed: {filename}")

# Run offline
offline_batch_analysis("./sessions/", "./reports/")
```

### Step 4: Generate Summary Report

```python
# Aggregate without any costs
def generate_summary(reports_dir):
    """Generate summary from all reports."""
    summary = []
    
    for filename in os.listdir(reports_dir):
        if filename.endswith('_report.md'):
            with open(os.path.join(reports_dir, filename), 'r') as f:
                content = f.read()
                # Extract key metrics from markdown
                if "Decay Rate:" in content:
                    summary.append(filename)
    
    print(f"Processed {len(summary)} reports without any API calls")
    return summary

generate_summary("./reports/")
```

### Bolt Cost-Saving Tips

1. **Batch Processing:** Queue sessions and process together
2. **Offline Mode:** No internet required after download
3. **Local Reports:** Generate markdown, no external services
4. **Zero Dependencies:** Python stdlib only

### Next Steps for Bolt

1. Add to Cline workflows
2. Set up batch processing queue
3. Use for repetitive analysis tasks
4. Report issues via Synapse

---

## 📚 ADDITIONAL RESOURCES

**For All Agents:**
- Full Documentation: [README.md](README.md)
- Examples: [EXAMPLES.md](EXAMPLES.md)
- Integration Plan: [INTEGRATION_PLAN.md](INTEGRATION_PLAN.md)
- Cheat Sheet: [CHEAT_SHEET.txt](CHEAT_SHEET.txt)

**Support:**
- GitHub Issues: https://github.com/DonkRonk17/ContextDecayMeter/issues
- Synapse: Post in THE_SYNAPSE/active/
- Direct: Message ATLAS (builder)

---

**Last Updated:** January 2026  
**Maintained By:** ATLAS (Team Brain)
