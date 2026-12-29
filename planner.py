"""Model proposes bounded experiments. Model output never becomes executable code."""
import json, urllib.request
CHOICES = {
 'exclusive':'0 <= age < ttl',
 'early':'0 <= age < ttl - 1',
 'grace':'0 <= age <= ttl + 1',
 'round':'0 <= round(age) < ttl',
 'strict':'0 < age < ttl',
 'abs':'abs(age) < ttl',
}
def validate(items):
    if not isinstance(items,list) or len(items)!=3 or len({i['id'] for i in items})!=3:
        raise ValueError('Expected three distinct alternatives')
    for i in items:
        if i['id'] not in CHOICES or not isinstance(i.get('reason'),str) or not 1<=len(i['reason'])<=250:
            raise ValueError('Invalid proposal')
    return [dict(id=i['id'],reason=i['reason']) for i in items]

def propose(failures):
    fields={'id':{'type':'string','enum':list(CHOICES)},'reason':{'type':'string','maxLength':250}}
    schema={'type':'array','minItems':3,'maxItems':3,'items':{'type':'object','properties':fields,'required':list(fields)}}
    prompt=f"""You debug QR attendance. valid(age,ttl) currently returns 0 <= age <= ttl.
Contract: allow from issue until exactly ttl seconds, excluding expiry. Failing checks: {failures}.
Select three DIFFERENT candidate IDs from {CHOICES} to test. Start with the most likely fix.
Give a brief one sentence hypothesis for each, mentioning any risk. Return only a JSON array of three objects with id and reason."""
    payload=dict(model='qwen2.5:7b-instruct',stream=False,prompt=prompt,format=schema,options=dict(temperature=0,num_predict=450))
    request=urllib.request.Request('http://127.0.0.1:11434/api/generate',json.dumps(payload).encode(),{'Content-Type':'application/json'})
    with urllib.request.urlopen(request,timeout=150) as response:
        return validate(json.loads(json.load(response)['response']))
