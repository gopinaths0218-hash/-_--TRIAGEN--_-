import os, json
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)

def demo_agents(data):
    event = data["event_type"]
    date = data["event_date"]
    guests = int(data["guests"])
    budget = float(data["budget"])
    location = data.get("location", "Venue to be confirmed")
    currency = data.get("currency", "INR")

    # Transparent demo estimates; these are planning suggestions, not vendor quotes.
    allocations = [
        ("Venue & setup", .25), ("Food & refreshments", .35),
        ("Audio / visual", .12), ("Decor & branding", .10),
        ("Activities & logistics", .10), ("Contingency", .08)
    ]
    split = [{"category": n, "amount": round(budget*p, 2), "share": int(p*100)} for n,p in allocations]
    agenda = [
        ("09:00", "Team arrival and venue setup", "Organising team"),
        ("09:45", "Guest registration and welcome", "Registration team"),
        ("10:00", "Opening and introductions", "Host / emcee"),
        ("10:20", "Main programme: " + event, "Programme team"),
        ("12:00", "Break and refreshments", "Hospitality team"),
        ("13:00", "Activities / sessions", "Activity leads"),
        ("15:30", "Closing, feedback and group photo", "Host / media team")
    ]
    checklist = [
        ("Confirm venue booking and capacity", "Before event"),
        ("Confirm food quantity and dietary needs", "3–5 days before"),
        ("Assign an owner to every programme segment", "3 days before"),
        ("Test microphone, speakers and projector", "1 day before"),
        ("Prepare registration list and signage", "1 day before"),
        ("Keep first-aid kit and emergency contacts ready", "Before doors open"),
        ("Track actual spending against the budget", "During event"),
        ("Collect feedback and settle vendor payments", "After event")
    ]
    issues = []
    if guests > 300:
        issues.append("Large guest count: confirm venue capacity, crowd flow, toilets and emergency exits.")
    if budget / max(guests,1) < 250:
        issues.append("Low per-person budget: validate food, venue and transport assumptions before committing.")
    if not location or location == "Venue to be confirmed":
        issues.append("Venue is not confirmed. Choose a venue and verify capacity, accessibility and permissions.")
    if not issues:
        issues.append("No major issue detected from the supplied fields. Confirm vendor quotes, venue capacity and local requirements.")
    mastermind = f"Break the {event.lower()} into venue, hospitality, programme, technical, safety and communication workstreams for {guests} guests on {date}."
    workhorse = f"Drafted a 7-part event run sheet, a {currency} {budget:,.0f} budget split, and an actionable checklist. Location: {location}."
    advocate = "Review required: " + " ".join(issues)
    return {
        "agents": [
            {"name":"Mastermind","role":"Strategist","status":"Plan created","output":mastermind},
            {"name":"Workhorse","role":"Executor","status":"Draft prepared","output":workhorse},
            {"name":"Devil's Advocate","role":"Risk reviewer","status":"Review completed","output":advocate}
        ],
        "schedule":[{"time":t,"task":task,"owner":owner} for t,task,owner in agenda],
        "budget":split,
        "checklist":[{"task":t,"when":w,"done":False} for t,w in checklist],
        "risks":issues,
        "total":round(budget,2),
        "per_guest":round(budget/max(guests,1),2),
        "note":"Demo mode uses transparent planning rules and sample estimates. Replace estimates with local vendor quotes before booking."
    }

def run_real_agents(data):
    # Optional OpenAI-compatible API integration. API key stays on the server.
    from openai import OpenAI
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    brief = json.dumps(data, ensure_ascii=False)
    def ask(system, extra=""):
        response = client.chat.completions.create(
            model=model,
            response_format={"type":"json_object"},
            messages=[
                {"role":"system","content":system + " Return valid JSON only. Be realistic; do not invent vendor quotes. " + extra},
                {"role":"user","content":"Create a practical event plan from this input: " + brief}
            ],
            temperature=0.4
        )
        return json.loads(response.choices[0].message.content)
    master = ask("You are Mastermind, an event planning strategist. Return keys: workstreams (array), schedule (array of objects with time, task, owner), assumptions (array).")
    worker = ask("You are Workhorse, the execution agent. Return keys: budget (array of objects with category, amount, share), checklist (array of objects with task, when, owner).", "Use this Mastermind plan as context: " + json.dumps(master))
    critic = ask("You are Devil's Advocate. Audit the plan. Return keys: risks (array of strings), corrections (array of strings), approved (boolean).", "Audit this plan: " + json.dumps({"mastermind":master,"workhorse":worker}))
    # One correction pass: reviewer findings are fed back to the strategist/executor.
    if critic.get("corrections"):
        revised = ask("You are Mastermind and Workhorse collaborating to revise a plan. Return keys: schedule, budget, checklist, revision_notes.", "Original plan: " + json.dumps({"mastermind":master,"workhorse":worker}) + " Reviewer corrections: " + json.dumps(critic["corrections"]))
        master["schedule"] = revised.get("schedule", master.get("schedule", []))
        worker["budget"] = revised.get("budget", worker.get("budget", []))
        worker["checklist"] = revised.get("checklist", worker.get("checklist", []))
        master["revision_notes"] = revised.get("revision_notes", [])
    return {
        "agents":[
            {"name":"Mastermind","role":"Strategist","status":"Plan created","output":json.dumps(master,ensure_ascii=False)},
            {"name":"Workhorse","role":"Executor","status":"Plan executed","output":json.dumps(worker,ensure_ascii=False)},
            {"name":"Devil's Advocate","role":"Risk reviewer","status":"Audit completed","output":json.dumps(critic,ensure_ascii=False)}
        ],
        "schedule":master.get("schedule",[]),
        "budget":worker.get("budget",[]),
        "checklist":worker.get("checklist",[]),
        "risks":critic.get("risks",[]),
        "corrections":critic.get("corrections",[]),
        "approved":critic.get("approved",False),
        "note":"AI-generated draft. Verify all details, prices, safety requirements and bookings."
    }

@app.get("/")
def home():
    return render_template("index.html", ai_enabled=bool(os.getenv("OPENAI_API_KEY")))

@app.post("/api/plan")
def plan():
    data = request.get_json(force=True)
    required = ["event_type","event_date","budget","guests"]
    if any(not data.get(k) for k in required):
        return jsonify({"error":"Please complete event type, date, budget and guest count."}), 400
    try:
        data["budget"] = float(data["budget"])
        data["guests"] = int(data["guests"])
        if data["budget"] <= 0 or data["guests"] <= 0:
            raise ValueError()
    except (ValueError, TypeError):
        return jsonify({"error":"Budget and guest count must be positive numbers."}), 400
    try:
        result = run_real_agents(data) if os.getenv("OPENAI_API_KEY") else demo_agents(data)
        result["mode"] = "AI agents" if os.getenv("OPENAI_API_KEY") else "Demo mode"
        return jsonify(result)
    except Exception as e:
        app.logger.exception("Planning failed")
        return jsonify({"error":"Agent run failed. Check the server configuration and API key."}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=True)