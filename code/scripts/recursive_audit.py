"""Run the frozen reporter with its archive dependency resolved.

The vote manifest pinned the original reporter before any of its test cases
ran. In that file audit() looks up x.archive, while x.seal imports archive
locally. Supply the same untouched function used for the original seal.
"""
import recursive_results as report
import recursive_trials as trials


def main():
    if report.x.read(trials.LAB/'vote/commit.json')['files']['code/scripts/recursive_results.py']!=trials.sha(report.__file__):
        raise ValueError('Frozen reporting code changed')
    report.x.archive=trials.archive
    report.run()


if __name__=='__main__':
    main()
