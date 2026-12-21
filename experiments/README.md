# Experiments

One folder per experiment, named `YYYY-MM-DD-short-name`. Each has a `README.md` with these sections:

- `## Question`
- `## Hypothesis`
- `## Method`
- `## Results`, where every result carries an evidence label from [CLAUDE.md](../CLAUDE.md) in backticks
- `## Limitations`
- `## Next step`

Put an experiment's tests next to its code as `test_*.py`. CI runs them and checks this layout. Pin any new packages in `requirements.txt`.
