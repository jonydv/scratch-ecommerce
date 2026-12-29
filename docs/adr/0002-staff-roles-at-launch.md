# 0002. Staff roles at launch

- Status: accepted
- Date: 2026-12-29

## Context

The plan said both "one `admin` and one `store_manager`" and "both people are `admin`".

## Decision

Both founders are `admin`. `store_manager` is defined in code but assigned to nobody until a first employee joins.

## Consequences

Either founder can cover for the other. The audit log records which person did each action.
