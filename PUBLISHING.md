# Publishing fanoutrelay

This repository is the public source for the PyPI package `fanoutrelay`.

PyPI Trusted Publishing can be configured before the first upload if you create a pending publisher. Do not store a PyPI token in GitHub.

## First PyPI publish and Trusted Publishing

1. Sign in at https://pypi.org and open **Publishing**.
2. Add a pending publisher:
   - PyPI project name: `fanoutrelay`
   - Owner: `fanoutrelay`
   - Repository name: `fanoutrelay-python`
   - Workflow name: `publish.yml`
   - Environment name: leave empty
3. Push this repository to `fanoutrelay/fanoutrelay-python`.
4. Tag and push:

```bash
git tag v0.1.0
git push origin v0.1.0
```

The `.github/workflows/publish.yml` workflow builds the sdist and wheel, then publishes with `pypa/gh-action-pypi-publish` using OIDC.

If the project already exists, add the same trusted publisher under the project's **Publishing** settings instead of a pending publisher.

## Checklist

- [ ] Push this repository to `fanoutrelay/fanoutrelay-python`
- [ ] Add the PyPI trusted publisher for `fanoutrelay` / `fanoutrelay-python` / `publish.yml`
- [ ] Tag `v0.1.0` after Trusted Publishing is configured
