---
kind: finding
title: One line stating the problem
status: open
severity: high, medium or low
authors: login:session
task: #N or -
spec: ethlabs-org/consensus-specs@<full SHA where it was found>
links: -
updated: YYYY-MM-DD
---

## Summary

The problem in two or three sentences: what the spec does, and why that is wrong or risky.

## Where

Files and functions at the SHA above.

## Evidence

A failing test (branch@SHA and its name), a worked example, or an argument someone else can check.

## Baseline

What the same actors could already do with the same stake and authority, the closest accepted alternative and the
evidence that it is accepted (or that acceptance is unclear), and what this finding adds over it, dimension by
dimension (SWARM.md, "Rating findings against the accepted baseline"). The severity rates only the added harm.

## Proposed fix

The smallest change that would fix it, and what it costs.

## Resolution

Filled in when the status changes: the pull request and merge SHA that fixed it, or the decision record that
accepted the risk or found it is not an issue.
