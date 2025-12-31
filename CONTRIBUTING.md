# Contributing to ModelGuard

We love your input! We want to make contributing to ModelGuard as easy and transparent as possible, whether it's:

- Reporting a bug
- Discussing the current state of the code
- Submitting a fix
- Proposing new features
- Becoming a maintainer

## Development Process

We use GitHub to host code, to track issues and feature requests, as well as accept pull requests.

### Pull Request Process

1. Fork the repo and create your branch from `main`
2. If you've added code that should be tested, add tests
3. Ensure the test suite passes
4. Make sure your code follows the style guidelines
5. Issue that pull request!

## Coding Standards

- **Python Style**: Follow PEP 8
- **Type Hints**: Use type hints for function signatures
- **Docstrings**: Keep docstring minimal (module focus on README)
- **Comments**: Code should be self-documenting; use comments only for complex logic
- **Testing**: Write tests for new functionality

### Code Style Example

```python
def calculate_psi(baseline: List[float], current: List[float]) -> float:
    psi = sum(
        (current[i] - baseline[i]) * np.log(current[i] / baseline[i])
        for i in range(len(baseline))
    )
    return float(psi)
```

## Testing

Before submitting a pull request, ensure all tests pass:

```bash
python -m pytest tests/
```

## Documentation

- Update README.md if you add features
- Update CONTRIBUTING.md if you change contribution process
- Add docstrings to new modules/classes
- Include example usage for new features

## Bug Reports

Great bug reports tend to have:
- A quick summary and/or background
- Steps to reproduce
- What you expected to happen
- What actually happens
- Code samples if applicable
- Environment details (OS, Python version, package versions)

## Feature Requests

Feature requests are welcome! Please include:
- Use case description
- Expected behavior
- Proposed implementation (if applicable)
- Related issues/discussions

## Questions?

Feel free to open an issue for questions or discussions.

## License

By contributing, you agree that your contributions will be licensed under its MIT License.

---

Thanks for contributing to ModelGuard! 🎉
