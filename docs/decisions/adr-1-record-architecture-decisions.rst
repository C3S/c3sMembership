.. _adr-1:

====================================
ADR-1: Record Architecture Decisions
====================================


:Status: Accepted
:Date: 2026-12-31


Context
-------

The architecture of the application is being changed step by step. During this
time old and new structures exist side by side. The code shows what was built
but not why, which alternatives were considered and which state is intended.


Decision
--------

Significant architecture decisions are recorded as architecture decision
records in ``docs/decisions/``.

- One file describes one decision. Records are numbered consecutively without
  leading zeros and referred to as ADR-1, ADR-2 and so on.
- Each record has a status, a date, the context, the decision, the alternatives
  if there were any and the consequences.
- The consequences are divided into advantages and disadvantages. If necessary,
  implications describe what has to be observed as a result.
- The status is *Proposed*, *Accepted* or *Superseded by ADR-n*.
- The content of an accepted decision is not rewritten. If a decision changes,
  a new record supersedes the old one.

The design chapter describes how the application is structured. The decision
records explain why.


Consequences
------------


Advantages
~~~~~~~~~~

- The reasons for a decision stay available, including those for decisions
  which were replaced later.
- Decisions are reviewed and versioned together with the code.


Disadvantages
~~~~~~~~~~~~~

- Writing a record takes some effort. It is therefore limited to decisions
  which affect the structure or are expensive to reverse.


References
----------

- Michael Nygard, `Documenting Architecture Decisions
  <https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions>`_
