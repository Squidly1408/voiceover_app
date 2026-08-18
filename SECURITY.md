# Security Policy

## Reporting a vulnerability

Please report suspected security issues privately by opening a security advisory or contacting the maintainers through the repository's security reporting flow.

Do not open public issues for security vulnerabilities.

## Scope

This project is a local CLI for generating narration from scripts and depends on `edge-tts` and `ffmpeg`. The primary security risk is around executing untrusted input or generated media commands, so users should avoid running scripts from untrusted sources without review.
