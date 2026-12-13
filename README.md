# mdtoc-refresher

A small Markdown table-of-contents refresher for notes and README files. It reads headings outside fenced code blocks and rewrites the lines between `<!-- TOC -->` and `<!-- /TOC -->`.

```markdown
<!-- TOC -->
<!-- /TOC -->
```

Run it with:

```sh
python mdtoc.py README.md
python mdtoc.py README.md --check
```

`--check` exits with 1 when the table is stale, which makes it useful in a pre-commit hook. Tests run with `python -m unittest discover -s tests`.
