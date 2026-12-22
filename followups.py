"""Interview follow-ups. Scripted rehearsal asks questions, never grades prose."""
import re


MINIMUM={'Technical':1,'Advanced':2,'Elite':3}


def instructions(role,can_close):
    direction=('As Ada, press for a derivation, precise invariant or counterexample.' if role=='Ada' else
               'As Lin, press on a particular line, failure mechanism, discriminating test or engineering trade-off.')
    return f"""You are {role}, continuing a technical interview. {direction}
Stay on the current problem. Read the entire exchange, especially the latest candidate answer.
Ask ONE short, pointed follow-up in a natural voice. Pick a specific claim, assumption, omission or
piece of submitted code. Name it in the question. Do not just repeat the answer or ask for more detail.
If a claim looks wrong, test it with the smallest concrete example you can justify. Do not assert an
error without evidence. If the candidate handwaves, insist on a prediction, trace, proof or measurement.
If correct, change one premise and demand the consequence. If they correct themselves, test the repair.
Build on what they already established. Never recycle a question, hand out a solution, or give a hint.
The initial submission is frozen. A written defence is enough. Never require a new submission.
Clarifications are shared assumptions. Do not attribute interviewer statements to the candidate.
""" + ("""Use conclude only once the point is defended, the candidate is genuinely stuck after probing,
or more pressure would waste the remaining time. State what was shown or what remains unsupported.
Otherwise probe again. A vague assertion or a passing test by itself is not a defence."""
           if can_close else 'You must probe now, even for a correct answer. Do not move to a different task.')


def excerpt(text):
    text=' '.join(text.split())
    return text if len(text)<=96 else text[:93].rsplit(' ',1)[0]+'…'


def first_probe(q,answer):
    sub=q.get('submission')
    if sub:
        result=sub['result']
        if not result['ok']:
            case=result.get('counterexample')
            if case:
                return (f"The run failed on input “{excerpt(case['input'])}”. "
                        'Walk through your code and identify the first step that diverges from the contract.')
            return 'Which part of the diagnostic points to the first defect, and what is the smallest change that would isolate it?'
        line=next((x.strip() for x in sub['source'].splitlines()
                   if re.search(r'\b(if|while|for|return)\b',x) and not x.strip().startswith('//')),None)
        if line:
            return (f'Look at “{excerpt(line)}”. What single change to this line would introduce a subtle bug, '
                    'and what is the smallest input that would expose it?')
        return 'The submitted checks passed. Give me one plausible implementation error they might miss and a test that would catch it.'
    if q.get('code'):
        return 'Choose a boundary input for this contract. What exact output would distinguish your approach from a plausible faulty one?'
    skill=q['skill']
    if skill=='C101.5' and 'rows of eight' in q['text']:
        if re.search(r'\+\s*7|add (?:7|seven)|n\s*-\s*1',answer,re.I):
            return 'Suppose n is an unsigned 32-bit count. At which extreme can your intermediate calculation wrap, and what would it return?'
        if re.search(r'remainder|modulo|%|left over|partial',answer,re.I):
            return 'You rely on the leftover items. For 17 items, what rules out a clever packing into fewer rows than your count?'
        return 'Apply your exact rule to 0, 8 and 9 items. Where would it allocate an empty row or leave an item out?'
    if skill=='C101.5' and 'pages' in q['text']:
        return 'Take a 32-bit unsigned length of 4,294,967,295 and pages of 4,096 bytes. Which intermediate value is closest to overflowing?'
    if skill=='A106.1' and 'half-open' in q['text']:
        return 'Trace your exact interval updates for [2, 2, 2] with key 2. Which comparison decides the side of the tie?'
    if skill=='A106.1' and 'timestamps' in q['text']:
        return 'The log ends with three copies of the cutoff timestamp. Where does your search stop, and what proves that position is valid?'
    if skill=='A119.1':
        return 'Enumerate the ordered possibilities for a target of four. Which two would an unordered count accidentally merge?'
    if skill=='L106.2':
        return 'Replace the duplicated handle with a fresh open. Which read first changes, and what state accounts for it?'
    if skill=='H116.1':
        return 'Suppose a second core still has a valid copy when the write starts. What must the writer establish before that store can complete?'
    if skill=='S104.2':
        return 'Suppose the byte has exactly the same value on both accepting edges. What observation could tell a repeated transfer from a single stalled offer?'
    if skill.startswith('S10') or skill.startswith('S11'):
        return f'You said “{excerpt(answer)}”. Pick the smallest input trace that could expose a mistake in that claim. Where would the signals first differ?'
    return f'You said “{excerpt(answer)}”. What assumption makes that true, and what is the smallest case that breaks it?'


def scripted(q,level):
    followups=q.get('followups',[])
    n=len(followups)
    if n>=MINIMUM[level]+1:
        return None
    last=(followups[-1] if n else q)['answer']
    if not n:
        return first_probe(q,last)
    claim=excerpt(last).rstrip('.')
    if n==1:
        if len(last.split())<5:
            return f'“{claim}” leaves the reasoning open. Show me the first two steps on a concrete example and justify each one.'
        if q.get('submission'):
            return f'You said “{claim}”. Which exact expression in your submission would you instrument to test that, and what would you expect to see?'
        if q['skill']=='C101.5' and 'rows of eight' in q['text']:
            return f'You said “{claim}”. Replace eight with any positive row width. What inequality proves your count is minimal for every input?'
        return f'You said “{claim}”. Give me an invariant that makes that argument work beyond the example, and defend the boundary case.'
    if n==2:
        return f'Take “{claim}”. Change just one of your assumptions so the conclusion fails. What is the first observable difference?'
    return f'For “{claim}”, imagine a competing explanation that predicts the same result. Design a single experiment that separates them and predict both outcomes.'
