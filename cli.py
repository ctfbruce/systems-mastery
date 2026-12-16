"""Terminal client. Shares real files, progress and grading with the local UI."""
import argparse
import json
import os
import shlex
import subprocess
import sys
from training import Course, Problem, EXERCISES


def main():
    parser=argparse.ArgumentParser(prog='mastery',description=__doc__)
    cmds=parser.add_subparsers(dest='cmd')
    web=cmds.add_parser('serve',help='Serve the dashboard on 127.0.0.1 (default)')
    web.add_argument('--port',type=int,default=8731)
    preview=cmds.add_parser('preview',help='Try the app with an empty temporary profile and live model calls disabled')
    preview.add_argument('--port',type=int,default=8732)
    labs=cmds.add_parser('labs',help='List workshops for a given day')
    labs.add_argument('day',type=int,choices=range(1,8))
    labs.add_argument('--minutes',type=int,help='Correct total practice minutes so far on this day')
    cmds.add_parser('today',help='Show the next session and saved progress')
    for command,meaning in [('start','Read lesson and create the working copy'),
                            ('check','Run tests without advancing'), ('hint','Show the next hint'),
                            ('submit','Grade and save the result'),('solution','Reveal the worked solution')]:
        sub=cmds.add_parser(command,help=meaning)
        sub.add_argument('exercise',nargs='?',help='Exercise ID (default next unfinished)')
        if command=='start':
            sub.add_argument('--edit',action='store_true',help='Open main.c using VISUAL or EDITOR')
        if command in ('submit','check'):
            sub.add_argument('--choice',type=int,help='Quiz option, starting at 1')
    validate=cmds.add_parser('validate',help='Check content without accessing a profile')
    validate.add_argument('--grade',action='store_true',help='Run reference and starter checks in isolation')
    backup=cmds.add_parser('backup',help='Copy the current profile into a new folder')
    backup.add_argument('destination')
    restore=cmds.add_parser('restore',help='Verify and restore a backup into a new folder')
    restore.add_argument('source')
    restore.add_argument('destination')
    cmds.add_parser('plan',help='Show today’s adaptive programme')
    args=parser.parse_args()
    if args.cmd in ('backup','restore','validate'):
        import maintenance
        from training import storage
        try:
            if args.cmd=='validate':
                return maintenance.validate(args.grade)
            new=maintenance.copy_profile(storage() if args.cmd=='backup' else args.source,args.destination)
            print('Verified profile copy',new)
            return
        except (Problem,OSError) as exc:
            parser.error(str(exc))
    if args.cmd=='preview':
        from tempfile import TemporaryDirectory
        from server import serve
        with TemporaryDirectory(prefix='mastery-preview-') as home:
            os.environ['MASTERY_HOME']=home
            os.environ.pop('MASTERY_INTERVIEW_PROVIDER',None)
            print('Preview only. This profile is discarded when you stop the server.',flush=True)
            serve(args.port,preview=True)
        return
    if not args.cmd or args.cmd=='serve':
        from server import serve
        serve(getattr(args,'port',8731))
        return
    course=Course()
    if args.cmd=='plan':
        p=course.programme()
        print(f"{p['spent']} of {p['budget']} minutes recorded")
        for x in p['picks']:
            print(f"{x['minutes']:>3} min  {x['title']} · {x['reason']}  #{x['route']}")
        return
    status=course.state()
    try:
        if args.cmd=='labs':
            if args.minutes is not None:
                course.adjust(args.day,args.minutes)
                status=course.state()
            d=status['days'][args.day-1]
            p=d['pace']
            print(f"Day {args.day} · {p['spent']} / 150 practice minutes")
            print('Complete the guided tasks to unlock these workshops.' if not d['practice'][0]['ready'] else 'Five workshops available.')
            for t in d['practice']:
                mark='✓' if t['done'] else '+' if t['id'] in p['suggested'] else ' '
                print(f"[{mark}] {t['id']} · {t['title']} · ~{t['minutes']} min")
            if p['suggested'] and d['practice'][0]['ready']:
                print('Suggested · ./mastery start',p['suggested'][0],'--edit')
            return
        if args.cmd=='today':
            d=status['days'][status['active']-1]
            print(f"Day {d['day']} · {d['title']}\n{d['goal']}\n")
            for t in d['tasks']:
                print('[✓]' if t['done'] else '[optional]' if t['optional'] else '[ ]',t['id'], '·', t['title'], '·', t['minutes'],'min')
            print(f"\n{status['done']}/{status['total']} passed · {status['due']} recall questions due")
            slot=d['placement']
            if slot['replaces'] and not slot.get('finished') and status['next']:
                print(f"Optional diagnostic · {slot['title']} · #challenge/{d['day']}")
            print(f"Learn independently with ./mastery labs {max(1,d['day']-int(status['next'] is not None))}")
            print('Next exercise ·',status['next'] or 'week complete')
            return
        k=args.exercise or status['next']
        if not k:
            raise Problem("You finished this week. Supply an exercise ID to revisit one.")
        if args.cmd in ('start','hint','solution'):
            ex=course.lesson(k) if args.cmd=='start' else course.help(k,args.cmd=='solution')
            if args.cmd=='hint':
                print('\n'.join(ex['hints']) or ex['explain'])
            elif args.cmd=='solution':
                print(ex['solution'] or ex['choices'][ex['answer']])
                print(ex['explain'])
            else:
                print(ex['title'],ex['theory'],ex['prompt'],sep='\n\n')
                if ex['kind']=='code':
                    print('\nEdit',ex['path'])
                    if args.edit:
                        subprocess.run([*shlex.split(os.environ.get('VISUAL') or os.environ.get('EDITOR') or 'vi'),ex['path']])
                else:
                    print(ex['question'])
                    for i,v in enumerate(ex['choices'],1):
                        print(i,v)
                print('./mastery submit',k,'--choice N' if ex['kind']=='quiz' else '')
            return
        choice=args.choice-1 if args.choice is not None else None
        if choice is not None and k in EXERCISES and EXERCISES[k]['kind']=='code':
            raise Problem("Use --choice only with a quiz.")
        result=course.attempt(k,args.cmd,choice)
        if 'results' in result:
            print(f"{result['passed']}/{result['total']} checks passed")
            if result.get('error'):
                print(result['error'],result.get('diagnostics',''))
            elif not result['ok']:
                print(json.dumps(result['results'][-1],ensure_ascii=False,indent=2))
        if not result['ok']:
            print('Try again. For a hint run ./mastery hint',k)
            sys.exit(1)
        print(result.get('explain','Success.'))
        if args.cmd=='submit':
            current=course.state()
            day=next(d for d in current['days'] if any(t['id']==k for t in d['tasks']+d['practice']))
            if day['practice'][0]['ready']:
                print('Your workshop plan · ./mastery labs',day['day'])
            print('Next guided exercise · '+(current['next'] or 'week complete'))
        else:
            print('Run ./mastery submit to record completion.')
    except (Problem,OSError,UnicodeError) as exc:
        parser.error(str(exc))
