"""Ticket decisions that must not depend on retrieval rank or generated wording."""
import re

CLOCK = re.compile(r"\b(1[0-2]|0?[1-9])(?::([0-5]\d))?\s*([ap])\.?m\b",re.I)
WINDOW = re.compile(r"\b(after|before|at)\s+"+CLOCK.pattern,re.I)
REQUEST = re.compile(
    r"\b(?:call(?:back)?|contact|reach|phone|ring)(?:\s+me)?(?:\s+back)?(?:\s+for)?\s*$"
    r"|\b(?:correction|actually|instead|make (?:it|that)|change (?:it|that|my callback)(?: to)?|update (?:it|my callback)(?: to)?)\b[\s,:-]*$",re.I)
CANCEL = re.compile(r"\b(?:cancel (?:the |my )?callback|(?:do not|don't|never) call me)\b",re.I)
QUESTION = re.compile(r"\b(?:what time|did i .*call|when .*(?:call|contact)|remember my .*time|what .*callback|which .*time)\b",re.I)
OFFER = "Would you like me to flag this for a technician?"
CONFIRM = re.compile(r"(?:yes|sure|ok|okay|go ahead)(?: please| do it| go ahead| please do)?")
HUMAN = r"(?:(?:a|an|the) )?(?:human(?: agent| support)?|real person|support agent|technician|supervisor|manager|representative)"
DIRECT = re.compile(
    r"(?:(?:yes |please |can you |could you |would you |i want to |i need to |i d like to )*)"
    r"(?:"
    r"(?:escalate|flag|hand off|transfer)(?: this| it| my ticket| this ticket| my case| this case)?(?: (?:to|for) "+HUMAN+r")?"
    r"|(?:connect me|transfer me|put me through|(?:can i |let me )?(?:speak|talk)) (?:with|to) "+HUMAN+
    r"|(?:i want|i need|i d like|request|get me) "+HUMAN+
    r"|human support|human agent"
    r")(?: please)?"
)


def consent(ticket,text):
    words = " ".join(re.findall(r"[a-z0-9]+",text.lower()))
    if DIRECT.fullmatch(words):
        return True
    if "?" in text or not ticket["messages"] or not CONFIRM.fullmatch(words):
        return False
    last = ticket["messages"][-1]
    if last["role"]!="agent" or last["session"]!=ticket["session"]:
        return False
    # Older saved examples predate the structured offer flag.
    return last.get("offered_handoff",last["text"].rstrip().endswith(OFFER) and last["text"].count("?")==1)


def clock(m):
    hour,minute,ap=m.groups()[-3:]
    return f"{int(hour)}"+(":"+minute if minute and minute!="00" else "")+f" {ap.upper()}M"


def change(text,previous=""):
    """None = no update. Empty string = explicit cancellation."""
    text=" ".join(text.lower().replace("’","'").split())
    result=None
    cancel=CANCEL.search(text)
    if cancel:
        result=""
    for match in WINDOW.finditer(text):
        before=text[:match.start()]
        clause=re.split(r"[.!?;]",before)[-1]
        if re.search(r"\b(?:did i|did you|have i|was i|was it|remember|previously|used to)\b",clause) and not re.search(r"\b(?:actually|instead|correction)\b",clause):
            continue
        if cancel and match.start()<=cancel.end()+1:
            continue
        if re.search(r"\b(?:not|never|don't|do not|did i|did you|i said|used to)(?:\s+\w+){0,3}\s*$",before):
            continue
        if REQUEST.search(before) or ((previous or result) and (
                not before.strip() or re.search(r"(?:instead|please|now)\b",text[match.end():])
                or re.search(r"\b(?:change (?:it|that|my callback) to|but)\s*$",before))):
            result=match[1]+" "+clock(match)
    if result is None and previous:
        # “Actually, make it 8 PM instead” preserves the existing relation.
        short=re.fullmatch(r"(?:actually[, ]+)?(?:make (?:it|that) |change it to )?("+CLOCK.pattern+r")(?: instead)?[.! ]*",text)
        if short:
            return previous.split()[0]+" "+clock(short)
    return result


def callback(messages,facts=()):
    """The append-only ticket sequence breaks ties, including within one session.

    Match recalled evidence to the latest explicit customer turn. An omitted or
    stale chunk can never roll back a correction. Do not parse AI quotes as edits.
    """
    value,source,seq="","",0
    for i,m in enumerate(messages,1):
        if m["role"]!="customer":
            continue
        edit=change(m["text"],value)
        if edit is not None:
            value,source,seq=edit,m["text"],i
    evidence=any("customer: "+source in f for f in facts) if source else False
    return value,seq,evidence


def refresh(ticket):
    start=max(0,int(ticket.get("memory_start",0)))
    value,index,verified=callback(ticket["messages"][start:],ticket.get("recall",[]))
    ticket.update(preference=value,preference_turn=index+start if index else 0,preference_recalled=verified)
    return ticket


def safe_context(facts):
    # Keep raw evidence in the inspector, but don't give the model old times
    # or historic confirmations to override the current support plan.
    return [line for fact in facts for line in fact.splitlines()
            if "agent:" not in line.lower() and not CLOCK.search(line)]


def consistent(reply,preference,handoff):
    times={clock(m) for m in CLOCK.finditer(reply)}
    if times and (not preference or times!={preference.split(" ",1)[1]}):
        return False
    normalized=" ".join(reply.lower().split())
    if preference and preference.lower() not in normalized:
        return False
    normalized=re.sub(r"\b(?:no appointment (?:has been |is )?|nothing (?:has been |is )?|not (?:yet )?)(?:booked|scheduled|escalated|flagged)\b","",normalized)
    # A preference is never an appointment, even after explicit escalation.
    if re.search(r"\b(?:will|shall|going to|we.ll|i.ll|to be|expect (?:a|our))\s+(?:be\s+)?(?:call(?:ing|ed)?|contact(?:ing|ed)?|reach(?:ing)? out|phone|arrange|schedule|book|dispatch|run a|perform a|callback)\b|\bwhen we call\b",normalized):
        return False
    if not handoff and re.search(r"\b(?:flagged|escalated|transferred|scheduled|booked|handed off|arranged|assigned|i.ll flag|i.ll escalate|will call you)\b",normalized):
        return False
    return True

