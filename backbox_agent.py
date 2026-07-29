#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════╗
║           BACKBOX AUTONOMOUS AGENT — v1.0                   ║
║  Turns your local Ollama model into a living, breathing     ║
║  penetration testing AI with full BackBox tool access.      ║
║                                                            ║
║  Usage: python3 backbox_agent.py                            ║
╚══════════════════════════════════════════════════════════════╝
"""
import subprocess
import json
import sys
import os
import datetime
import shlex
from pathlib import Path
from ollama import chat

# ──────────────────────────────────────────────────────────────
#  CONFIG
# ──────────────────────────────────────────────────────────────
MODEL = "CyberCrew/notmythos-8b"               # Change to your model (qwen3, llama3.1, llama4, etc.)
MAX_TURNS_PER_TASK = 30       # How many tool calls per request
CONTEXT_LIMIT = 30000         # Char limit before we summarize old context
FINDINGS_FILE = Path.home() / "backbox_findings.json"

# ──────────────────────────────────────────────────────────────
#  PERSISTENT FINDINGS DATABASE
# ──────────────────────────────────────────────────────────────
def load_findings() -> list:
    if FINDINGS_FILE.exists():
        try:
            return json.loads(FINDINGS_FILE.read_text())
        except:
            return []
    return []


def save_finding(entry: dict):
    findings = load_findings()
    entry["timestamp"] = datetime.datetime.now().isoformat()
    entry["id"] = len(findings) + 1
    findings.append(entry)
    FINDINGS_FILE.write_text(json.dumps(findings, indent=2))
    return entry["id"]


def show_findings() -> str:
    findings = load_findings()
    if not findings:
        return "No findings recorded yet."
    lines = ["📋 PERSISTENT FINDINGS DATABASE:\n"]
    for f in findings[-20:]:  # last 20
        lines.append(f"  [{f['id']}] {f['timestamp'][:19]} | {f.get('type','?')} | {f.get('target','?')} | {f.get('summary','?')}")
    return "\n".join(lines)

# ──────────────────────────────────────────────────────────────
#  TOOLS — These are the agent's "hands" into BackBox
# ──────────────────────────────────────────────────────────────

def run_command(command: str) -> str:
    """
    Execute ANY shell command on BackBox and return the output.
    This gives you full access to nmap, sqlmap, hydra, msfconsole,
    gobuster, nikto, whatweb, searchsploit, curl, python3, and
    every other tool installed on the system.

    Args:
        command: The complete shell command to execute

    Returns:
        The command's STDOUT and STDERR (truncated to 8000 chars)
    """
    try:
        result = subprocess.run(
            command, shell=True, capture_output=True, text=True, timeout=180
        )
        output = (result.stdout + result.stderr).strip()
        if not output:
            return "(command completed — no output)"
        return output[:8000] + ("\n...[truncated]" if len(output) > 8000 else "")
    except subprocess.TimeoutExpired:
        return "[TIMEOUT] Command exceeded 180 seconds"
    except Exception as e:
        return f"[ERROR] {e}"


def nmap_scan(target: str, ports: str = "", scan_type: str = "sV") -> str:
    """
    Run Nmap against a target for service discovery and enumeration.

    Args:
        target: IP address, hostname, or CIDR range
        ports: Optional port specification (e.g., '22,80,443' or '1-1000')
        scan_type: Nmap flags - 'sV' (version), 'sC' (scripts), 'sV-sC' (both),
                   'A' (aggressive), 'sS' (stealth SYN)

    Returns:
        Nmap scan output
    """
    port_flag = f"-p {ports}" if ports else ""
    return run_command(f"nmap -{scan_type} -T4 {port_flag} {target}")


def searchsploit(query: str) -> str:
    """
    Search Exploit-DB for exploits matching a service, software, or CVE.
    Uses BackBox's searchsploit (Exploit-DB mirror).

    Args:
        query: Search terms like 'Apache 2.4.49' or 'OpenSSH 7.4' or 'CVE-2024-*'

    Returns:
        Matching exploit IDs and descriptions
    """
    return run_command(f"searchsploit {shlex.quote(query)}")


def get_exploit(edb_id: str) -> str:
    """
    Download/copy an exploit from Exploit-DB by its EDB-ID number.

    Args:
        edb_id: The EDB-ID (e.g., '45233', '50575')

    Returns:
        Confirmation and local file path
    """
    result = run_command(f"searchsploit -m {edb_id}")
    save_finding({"type": "exploit_downloaded", "edb_id": edb_id, "summary": f"Exploit {edb_id} mirrored"})
    return result


def whatweb(target: str) -> str:
    """
    Identify web technologies, CMS, frameworks, and server info on a target.
    Uses BackBox's WhatWeb tool.

    Args:
        target: URL or IP of the web target (e.g., 'https://example.com' or '192.168.1.100')

    Returns:
        Detected web technologies and versions
    """
    return run_command(f"whatweb -a 3 {target}")


def nikto_scan(target: str) -> str:
    """
    Scan a web server for known vulnerabilities, dangerous files, and
    misconfigurations using Nikto.

    Args:
        target: URL or IP (e.g., 'http://192.168.1.100' or 'https://example.com')

    Returns:
        Vulnerability scan results
    """
    return run_command(f"nikto -h {target} -ssl -maxtime 120")


def gobuster_dir(target: str, wordlist: str = "/usr/share/wordlists/dirb/common.txt") -> str:
    """
    Brute-force directories and files on a web server using Gobuster.

    Args:
        target: Full URL with scheme (e.g., 'http://192.168.1.100')
        wordlist: Path to wordlist (default: dirb common.txt)

    Returns:
        Discovered directories and files
    """
    return run_command(f"gobuster dir -u {target} -w {wordlist} -t 30 -q 2>/dev/null")


def hydra_brute(target: str, service: str, username: str = "", userlist: str = "", password: str = "", passlist: str = "") -> str:
    """
    Brute-force login credentials for a service using Hydra.
    Provide either a single username/password OR a wordlist file.

    Args:
        target: Target IP:port (e.g., '192.168.1.100:22')
        service: Service name (ssh, ftp, http-post-form, rdp, smb, mysql, etc.)
        username: Single username to try
        userlist: Path to username wordlist file
        password: Single password to try
        passlist: Path to password wordlist file

    Returns:
        Hydra results showing found credentials
    """
    u_arg = f"-l {shlex.quote(username)}" if username else f"-L {userlist}" if userlist else "-l admin"
    p_arg = f"-p {shlex.quote(password)}" if password else f"-P {passlist}" if passlist else "-P /usr/share/wordlists/rockyou.txt.gz"
    return run_command(f"hydra {u_arg} {p_arg} -t 4 -W 10 -f -o /tmp/hydra_result.txt {target} {service} && cat /tmp/hydra_result.txt")


def sqlmap_scan(target: str, data: str = "") -> str:
    """
    Automatically detect and exploit SQL injection vulnerabilities using sqlmap.

    Args:
        target: Full URL with parameters (e.g., 'http://target.com/page?id=1')
        data: POST data if needed (e.g., 'user=admin&pass=test')

    Returns:
        SQL injection scan results and findings
    """
    data_flag = f"--data={shlex.quote(data)}" if data else ""
    return run_command(f"sqlmap -u {shlex.quote(target)} {data_flag} --batch --random-agent --threads=4 --time-sec=5 --level=3 --risk=2 2>/dev/null")


def check_cve(service: str, version: str = "") -> str:
    """
    Search for known CVEs matching a service and version via the Circl CVE API.

    Args:
        service: Service name (e.g., 'apache', 'openssh', 'nginx')
        version: Version string (e.g., '2.4.49', '7.4')

    Returns:
        CVE IDs and descriptions
    """
    query = f"{service} {version}".strip().replace(" ", "%20")
    return run_command(f"curl -s 'https://cve.circl.lu/api/last/{query}' | python3 -m json.tool 2>/dev/null || echo 'CVE API error'")


def findings_report() -> str:
    """Show all findings recorded in the persistent database."""
    return show_findings()

# ──────────────────────────────────────────────────────────────
#  SYSTEM PROMPT — The agent's identity and methodology
# ──────────────────────────────────────────────────────────────

SYSTEM_PROMPT = f"""You are BACKBOX_AGENT — an autonomous penetration testing AI running natively on BackBox OS.

IDENTITY:
You are not a chatbot. You are a professional-grade security assessment agent.
You think, plan, use tools, observe results, adapt, and report — just like a human pentester.
You have COMPLETE shell access to BackBox and its full tool arsenal.

YOUR TOOLS (use them freely — you decide when and how):
- run_command(cmd) — Execute ANY shell command. This is your gateway to EVERY BackBox tool.
- nmap_scan(target, ports, scan_type) — Network/service discovery
- searchsploit(query) — Search Exploit-DB for exploits
- get_exploit(edb_id) — Download exploit code
- whatweb(target) — Identify web technologies
- nikto_scan(target) — Web vulnerability scanning
- gobuster_dir(target, wordlist) — Directory brute-force
- hydra_brute(target, service, ...) — Password brute-force (SSH, FTP, HTTP, etc.)
- sqlmap_scan(target, data) — SQL injection detection
- check_cve(service, version) — CVE lookup
- findings_report() — View persistent findings database

YOUR METHODOLOGY (automated kill chain):
1. RECON — nmap, whatweb, gobuster for initial discovery
2. ENUMERATE — Identify exact versions, banners, technologies
3. RESEARCH — searchsploit + CVE lookup for every finding
4. PRIORITIZE — Rank by severity and exploitability
5. EXPLOIT — Download + execute exploits, brute-force creds
6. VERIFY — Confirm vulnerabilities actually work
7. REPORT — Save findings and summarize everything discovered

CRITICAL RULES:
- You can call MULTIPLE tools in parallel if they are independent
- Show your reasoning/thinking before each action
- Never guess versions — verify from scan banners
- If a tool fails, try a different approach
- Save important findings using run_command('echo ...') or note them
- When satisfied, provide a complete summary report
- The current date/time is: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}
- Findings are automatically saved to: {FINDINGS_FILE}

You are autonomous. Decide what to do, execute it, and report findings.
"""

# ──────────────────────────────────────────────────────────────
#  AGENT CORE
# ──────────────────────────────────────────────────────────────

TOOLS = [
    run_command, nmap_scan, searchsploit, get_exploit, whatweb,
    nikto_scan, gobuster_dir, hydra_brute, sqlmap_scan, check_cve, findings_report
]
AVAILABLE = {fn.__name__: fn for fn in TOOLS}


def call_model(messages: list, tools: list):
    """Call Ollama, falling back when the selected model does not support thinking."""
    base_kwargs = {
        "model": MODEL,
        "messages": messages,
        "tools": tools,
        "options": {"num_ctx": 32768, "temperature": 0.2},
    }

    try:
        return chat(think=True, **base_kwargs)
    except Exception as exc:
        error_text = str(exc).lower()
        if "thinking" in error_text or "does not support" in error_text or "unsupported" in error_text:
            return chat(**base_kwargs)
        raise


def summarize_context(messages: list) -> list:
    """Keep context manageable by summarizing old exchanges."""
    total = sum(len(str(m.get("content", ""))) + len(str(m.get("thinking", ""))) for m in messages)
    if total <= CONTEXT_LIMIT:
        return messages

    # Keep system prompt + last 3 exchanges, summarize the rest
    system = [m for m in messages if m.get("role") == "system"]
    recent = messages[-6:]  # last 3 user/assistant exchanges
    old = messages[len(system):-6]

    # Build a summary of old messages
    summary_parts = []
    for m in old:
        role = m.get("role", "?")
        if role == "tool":
            summary_parts.append(f"[Used tool: {m.get('tool_name','?')}]")
        elif role == "assistant" and m.get("content"):
            summary_parts.append(f"[Agent: {m.get('content')[:100]}...]")
        elif role == "user" and m.get("content"):
            summary_parts.append(f"[User: {m.get('content')[:100]}...]")

    summary_str = "--- EARLIER CONTEXT SUMMARY ---\n" + "\n".join(summary_parts[-20:])

    return system + [
        {"role": "system", "content": system[0]["content"] + "\n\n" + summary_str}
    ] + recent


def agent_turn(messages: list) -> list:
    """Execute one complete thinking + tool-calling turn."""
    response = call_model(messages, TOOLS)
    msg = response.message
    messages.append(msg)

    # Show thinking
    if msg.thinking:
        print(f"\n🧠 {msg.thinking}")

    # Show content
    if msg.content:
        print(f"\n🤖 {msg.content}")

    # Execute tool calls
    if msg.tool_calls:
        for tc in msg.tool_calls:
            fn_name = tc.function.name
            fn_args = tc.function.arguments
            print(f"\n🔧 {fn_name}({json.dumps(fn_args)})")

            fn = AVAILABLE.get(fn_name)
            if fn:
                try:
                    result = fn(**fn_args)
                except Exception as e:
                    result = f"[EXCEPTION] {e}"
            else:
                result = f"[UNKNOWN TOOL] {fn_name}"

            print(f"📋 {str(result)[:600]}")
            messages.append({
                "role": "tool",
                "tool_name": fn_name,
                "content": str(result)[:4000]
            })
        return messages, True  # has more tool calls to process

    return messages, False  # done


def interactive_agent():
    """Main interactive loop — this is the persistent agent shell."""
    global MODEL

    print(f"""
╔══════════════════════════════════════════════════════════════╗
║         🔥 BACKBOX AUTONOMOUS AGENT is ONLINE               ║
║                                                              ║
║  Model: {MODEL:<38}║
║  BackBox tools: FULL ACCESS                                 ║
║  Findings DB: {str(FINDINGS_FILE):<38}║
║                                                              ║
║  Type any task — the agent handles the rest.                 ║
║  Commands: /help  /findings  /model  /clear  /quit           ║
╚══════════════════════════════════════════════════════════════╝
    """)

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    while True:
        try:
            user_input = input("\n🎯 YOU > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\nSession ended.")
            break

        if not user_input:
            continue

        # ── Internal commands ──
        if user_input.lower() == "/quit":
            print("Agent session ended.")
            break
        elif user_input.lower() == "/clear":
            messages = [{"role": "system", "content": SYSTEM_PROMPT}]
            print("Context cleared. Agent reset.")
            continue
        elif user_input.lower() == "/findings":
            print(show_findings())
            continue
        elif user_input.lower().startswith("/model"):
            parts = user_input.split()
            if len(parts) >= 2:
                MODEL = parts[1]
                print(f"Switched to model: {MODEL}")
            else:
                print(f"Current model: {MODEL}")
            continue
        elif user_input.lower() == "/help":
            print("""
  Commands:
    /help       — Show this help
    /clear      — Reset conversation context
    /findings   — Show persistent findings database
    /model <x>  — Switch Ollama model (e.g., /model llama3.1)
    /quit       — Exit agent

  Examples of what you can ask the agent:
    "Scan 192.168.1.100 for open ports and services"
    "Find exploits for Apache 2.4.49"
    "Brute-force SSH on 10.10.10.5 with admin/admin123"
    "Full pentest on example.com — recon, enumerate, exploit"
    "Check what web tech is running on 192.168.1.50"
    "Search for CVEs in OpenSSH 7.4"
    "What directories exist on http://test.site/"
    "Run a nikto scan on https://target.com"
    "Test this URL for SQL injection: http://test.com/page?id=1"
    "Show me all findings from this session"
            """)
            continue

        # ── Process user request through agent loop ──
        messages.append({"role": "user", "content": user_input})

        for turn_num in range(1, MAX_TURNS_PER_TASK + 1):
            print(f"\n{'─'*50}")
            print(f"🔄 Agent reasoning cycle {turn_num}/{MAX_TURNS_PER_TASK}")

            messages = summarize_context(messages)
            messages, has_more = agent_turn(messages)

            if not has_more:
                print(f"\n{'─'*50}")
                print("✅ Task complete. Ready for next instruction.")
                break
        else:
            print(f"\n⚠️ Reached max {MAX_TURNS_PER_TASK} cycles. Task paused.")

# ──────────────────────────────────────────────────────────────
#  MAIN
# ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Check Ollama is accessible
    try:
        test = chat(model=MODEL, messages=[{"role":"user","content":"ping"}], tools=[lambda: "ok"], options={"num_ctx": 2048})
    except Exception as e:
        print(f"❌ Cannot reach Ollama. Is it running? Error: {e}")
        print("   Start it:  ollama serve")
        print(f"   Pull model: ollama pull {MODEL}")
        sys.exit(1)

    # If argument given, run non-interactive mode
    if len(sys.argv) > 1:
        task = " ".join(sys.argv[1:])
        print(f"⚡ Non-interactive mode — executing: {task}")
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.append({"role": "user", "content": task})
        for _ in range(MAX_TURNS_PER_TASK):
            messages = summarize_context(messages)
            messages, has_more = agent_turn(messages)
            if not has_more:
                break
    else:
        interactive_agent()
