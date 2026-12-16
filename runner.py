"""Trusted task dispatch. No execution fallback outside the sandbox."""
from grader import grade, experiment


def assess(task,source,stdin=None):
    if task['kind']!='code':
        return dict(ok=False,error='This environment is unavailable.',unavailable=True)
    if stdin is not None:
        return experiment(source,stdin,task.get('harness',''))
    return grade(source,task['cases'],task.get('harness',''))

