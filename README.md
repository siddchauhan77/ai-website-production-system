# AI Website Production System

Builds a five-page Entropy Studios reference website from an approved specification and sourced fact registry.

## Live website

[View the generated production site](https://ai-website-production-system.vercel.app)

The deployed output includes responsive pages, conversion tracking hooks, a public email inquiry flow, sitemap generation, and a machine-readable QA report.

## Generate and validate

```bash
python3 siteops.py validate examples/entropy-studios
python3 siteops.py generate examples/entropy-studios --dist dist
python3 siteops.py qa dist
python3 preview_server.py --dist dist
```

## Run tests

```bash
python3 -m unittest discover -s tests -v
```

## Product boundary

The system uses deterministic templates instead of model-generated copy. This preserves provenance and gives later AI generation a stable evaluation baseline. The live reference site uses abstract visual direction because client photography was not bundled into this repository.
