"""Run all lecture checks or specify chapter codes, e.g. python3 -B check.py A119."""
from index import HERE, build
from verify import run

if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Checks need enabled assertions. Please run without -O.')
    if build() != (HERE / 'README.md').read_text():
        raise SystemExit('Index out of date. Run python3 -B index.py after checking titles.')
    run()
