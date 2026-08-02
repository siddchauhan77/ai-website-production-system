# AI Website Production System MVP

Builds a five-page Entropy Studios reference website from an approved specification and sourced fact registry.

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

## Current boundary

The MVP uses deterministic templates instead of model-generated copy. This preserves provenance and gives the next AI generation phase a stable evaluation baseline. Production deployment remains out of scope until preview approval.

