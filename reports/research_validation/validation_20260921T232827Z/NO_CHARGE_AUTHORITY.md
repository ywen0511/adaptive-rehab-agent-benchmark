# NO_CHARGE_AUTHORITY — Gate Z satisfied by owner confirmation

**Kind:** `human_confirmation` (allocation-specific confirmation from the responsible human)
**Source:** the repository owner, who directs this work and holds the account
**Date:** 2026-09-22
**Reference:** this file; the exchange is recorded in the session transcript for
`validation_20260921T232827Z`

## What was asked

The owner was asked for a statement that GPU hours on this allocation cost them nothing, scoped
explicitly to:

- account `kztrgg`
- queues `gpu_large_shared` and `gpu_rnd`
- hosts gc172, gc173, gc175, gc176, gc177, gc213, gc214

It was stated in the same request that a general instruction that the work "must be free" would
**not** qualify, because that is a constraint on the agent rather than a statement about the
allocation's terms, and that what was needed was a statement about this allocation's fees.

## What was confirmed

> "I confirm the gpu hours doe not cost anything."

Given in direct response to the scoped request above, and therefore read as covering that account,
those queues and those hosts.

## How this is weighted

This is a **human confirmation from the account holder**, which §3 of the governing prompt accepts.
It is deliberately *not* recorded as an allocation policy document or an administrative statement
from the operators of the cluster, because it is neither; those would be stronger and independently
checkable. A reader who wants a stronger basis should obtain a written allocation policy.

What this does **not** establish, and is not claimed:

- that the institution books no internal cost anywhere for these hours — only that the owner
  states they incur no additional monetary charge;
- anything retrospective about whether earlier jobs were charged.

The gate checks applicability (account, queue, host) and staleness (365 days) on every request, so
this confirmation cannot be silently reused for a different allocation or indefinitely.
