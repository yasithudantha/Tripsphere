
# Contributing to TripSphere

Thank you for contributing to TripSphere.

All contributors must follow the development, Git, security, and code review guidelines described below.

## 1. Branch Naming Conventions

Never develop new features directly on the `main` branch.

Create a separate branch for each task.

Use the following naming conventions:

### Feature Branches

For new features:

```text
feat/<sprint>-<short-name>
```

Example:

```text
feat/S01-monorepo-setup
feat/S02-user-authentication
```

### Documentation Branches

For documentation changes:

```text
docs/<sprint>-<short-name>
```

Example:

```text
docs/S01-project-documentation
```

### Bug Fix Branches

For bug fixes:

```text
fix/<issue-id>-<short-name>
```

Example:

```text
fix/123-login-validation
```

## 2. Commit Message Guidelines

Write clear and meaningful commit messages.

Recommended format:

```text
<type>: <short description>
```

Examples:

```text
feat: initialize monorepo structure
docs: add project README
fix: correct database connection settings
test: add authentication integration tests
```

Common commit types:

- feat: New feature
- fix: Bug fix
- docs: Documentation changes
- test: Testing changes
- refactor: Code restructuring
- chore: Maintenance and configuration

## 3. Pull Request Rules

All changes must be submitted through a Pull Request.

Before creating a Pull Request:

1. Make sure your branch is based on the latest `main`.
2. Complete the assigned task.
3. Run relevant tests.
4. Run linting and type checks where applicable.
5. Review your own changes.
6. Ensure no secrets or restricted files are included.
7. Update relevant documentation.

## 4. Pull Request Review Requirements

Every Pull Request must:

- Have a meaningful title.
- Include the relevant Task ID.
- Include related Requirement IDs when applicable.
- Explain the changes made.
- Include testing and verification evidence.
- Pass applicable automated checks.
- Receive at least one reviewer approval before merging.

For a solo project, the author should still complete a self-review and verify all checks before merging.

## 5. Security Rules

Never commit:

- `.env` files or real API keys.
- Database production passwords.
- Private certificates or keys.
- Raw or processed datasets.
- Large model checkpoints or weights.
- Uploaded user documents or personally identifiable information (PII).

Use `.gitignore` and `.gitattributes` correctly.

## 6. Code Quality Rules

- Follow the existing project structure.
- Use meaningful variable and function names.
- Write reusable and maintainable code.
- Add tests for new functionality where appropriate.
- Update documentation when implementation changes.
- Avoid unnecessary changes to unrelated files.

## 7. Merge Rules

- Do not push unfinished work directly into `main`.
- Do not merge Pull Requests with failing required checks.
- Resolve review comments before merging.
- Keep the `main` branch stable.

## 8. Final Principle

Every contribution should improve TripSphere without compromising code quality, security, maintainability, or project consistency.
