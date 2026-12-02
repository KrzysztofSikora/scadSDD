"""Deterministic process tools used by the skills in .claude/skills/.

Every tool prints a short report and exits 0 (OK) or non-zero (problem /
blocked), so a skill can rely on the exit code instead of judgement.
"""
