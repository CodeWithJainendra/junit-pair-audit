# JUnit pair audit

Compare repeated test reports from a baseline and a candidate build. The checker verifies that existing tests pass on both builds and that each new test fails on the baseline for the intended reason and passes on the candidate.

## Run locally

Use Python 3.9 or newer. No installation or network connection is needed.

```sh
python3 -m unittest -v
python3 audit.py reports --rounds 2 --base 5 --new 8 --contains "expected mismatch"
```

The example expects two pairs of runs with five existing tests and eight new tests in each build. Adjust the counts to match your suite. Repeat `--contains` for each required substring. Omit the option to check outcomes without classifying the cause of failure.

Place four files in each of `reports/clean`, `reports/reference`, `reports/clean2` and `reports/reference2`. For further rounds append 3, 4 and so on.

| Files | Clean build | Reference build |
| --- | --- | --- |
| base.xml and base.rc | All pass, exit 0 | All pass, exit 0 |
| new.xml and new.rc | All fail, exit 1 | All pass, exit 0 |

Use unnamespaced JUnit XML and plain integer exit codes. Test identity combines class and case name. Order may vary. Skipped tests, duplicate or changed identities, overlapping suites, invalid durations and inconsistent totals fail validation.

## Limits

Use trusted local reports. This checks recorded results and does not execute the original test suite, authenticate a build or establish whether the assertions are sufficient. The included unit tests generate temporary synthetic data. Keep real reports and project files outside the public repository.
