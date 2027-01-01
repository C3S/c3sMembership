.. _adr-3:

=======================================
ADR-3: Entities Contain Their Own Rules
=======================================


:Status: Accepted
:Date: 2027-01-01


Context
-------

The domain model is meant to represent the truth of the application at any
time: every entity is in a state which is valid from a business point of view.
If entities were mere data structures then any code could put them into a state
which contradicts their meaning.

This is the case today. For example, only the view checks that a reduction does
not increase the dues. The dues account itself accepts any amount. It must be
clear which rules belong to the domain model and which belong to the
application layer.


Decision
--------

The domain model contains the rules which define the meaning of its data and
enforces them. The application layer contains the processes.

- The domain model answers: What is true? Which states and transitions are
  valid?
- The application layer answers: What happens when, in which order and with
  whom?


Kinds of Rules
~~~~~~~~~~~~~~

The domain model contains two kinds of rules:

Invariant
    Applies to every state. For example, a dues account is balanced if and only
    if its balance is zero.

Transition rule
    Applies at the moment of a change and not necessarily afterwards. For
    example, a general assembly can only be scheduled for today or later. Once
    it has taken place its date is in the past, which is a valid state.


Place of a Rule
~~~~~~~~~~~~~~~

#. An invariant or transition rule of one entity belongs to this **entity**.
   Further values which it needs are passed as parameters.
#. A rule which involves several entities, or which would make an entity depend
   on another entity it must not know, belongs to a **domain service**.
#. Everything which needs a port or coordinates several steps belongs to a
   **use case** in the application layer.

A domain service is a function or class which contains a business rule but has
no state of its own to be stored. It is part of the domain layer, next to the
entities. It only works with the entities and values passed to it and does not
use ports. This distinguishes it from a use case, which loads the entities,
calls entities and domain services and triggers effects such as emails.

.. list-table:: Examples
   :header-rows: 1
   :widths: 50 15 35

   * - Rule
     - Place
     - Reason
   * - A dues account with a balance of zero is balanced.
     - Entity
     - Invariant
   * - Whether someone is a member at a given date.
     - Entity
     - Follows from its own data and the date passed to it
   * - Dues can only be reduced, not increased.
     - Entity
     - Transition rule
   * - A general assembly can only be scheduled for today or later.
     - Entity
     - Transition rule, the current date is passed to it
   * - An applicant can only be admitted if the signed application and the
       payment were received and the board of directors has decided. The date
       of the decision must not be in the future.
     - Entity
     - Transition rule, the current date is passed to it
   * - The initial dues amount depends on the quarter in which the membership
       started.
     - Domain service
     - Rule of the dues about a member, but the member must not know the dues
   * - Reducing dues cancels the invoice, creates a new one unless the dues are
       reduced to zero, and sends an email.
     - Use case
     - Process involving several participants


Enforcement
~~~~~~~~~~~

- The state of an entity is only changed through methods named after the
  business operation. Attributes are private by convention, indicated by a
  leading underscore, and are readable through properties without a setter.
  Setting such a property raises an error.
- A method checks its rules before it changes anything. If a rule is violated,
  it raises an exception defined in the domain layer and leaves the entity
  unchanged.
- The constructor only creates valid entities.

The reduction of dues shows how entity and use case work together::

    # domain
    class Dues:
        @property
        def amount(self):
            return self._amount

        @property
        def balance(self):
            return self._balance

        @property
        def is_balanced(self):
            return self._balance == 0

        def reduce_to(self, amount):
            if not 0 <= amount < self._amount:
                raise InvalidReductionError(amount)
            self._balance -= self._amount - amount
            self._amount = amount

    # application
    class ReduceDues:
        def __call__(self, member_id, year, amount):
            dues = self._dues.get(member_id, year)
            dues.reduce_to(amount)
            today = self._clock.today()
            reversal = self._cancel_invoice(dues, today)
            invoice = self._create_invoice(dues, today)
            self._emails.send_dues_reduction(dues, reversal, invoice)

The use case makes the process happen but cannot bypass the rule: an invalid
reduction raises an error before an invoice is cancelled or an email is sent.
The example is simplified, for instance the originally calculated amount is not
kept.


Current Time
~~~~~~~~~~~~

The current time comes from the outside like any other external information.
The application layer defines a port for it, the clock. Use cases read the
clock and pass the date or time to the domain model as a parameter. Entities
and domain services never determine the current time on their own.


Validation of User Input
~~~~~~~~~~~~~~~~~~~~~~~~

Forms validate user input on their own in order to give helpful feedback, for
example on missing or malformed values. This does not replace the rules of the
domain model, which ensure consistency regardless of where a change comes from.


Alternatives
------------

Entities without any rules
    Strictly separates data and logic. However, every use case has to ensure
    valid states on its own, which leads to duplicated or missing rules. Martin
    Fowler describes this as an anemic domain model.

All rules in domain services
    Keeps the rules in the domain layer and in one kind of place. However, the
    entities remain mere data structures and nothing prevents code from
    changing them without calling the service.

Rules in forms and views
    This is partly the current state, for example for the date of a
    resignation. Errors can be displayed right at the field. However, the rules
    do not apply to scripts, imports and other views.

Rules as database constraints
    Apply to every write access, even without the application. However, they
    can hardly express transitions, are difficult to test and report violations
    late and in technical terms. They remain useful in addition, for example
    for uniqueness.

Entities only report violations
    Entities offer methods such as ``can_be_reduced`` and leave it to the use
    case to call them. This is simple, but a forgotten call goes unnoticed.


Consequences
------------


Advantages
~~~~~~~~~~

- Entities protect their own consistency regardless of who uses them.
- Rules can be tested directly, without a database or test doubles for ports.
- Rules depending on the current time can be tested with any date.


Disadvantages
~~~~~~~~~~~~~

- It has to be decided for each rule where it belongs. This is not always
  obvious.
- Some rules are needed for a single entity as well as for a database query.
  For example, an entity answers whether someone is a member, while listing all
  members requires the same rule as a query filter. Such a rule is implemented
  twice, in Python and in SQL, and both must be kept consistent.
- Properties and methods require more code than public attributes.
- Python does not prevent access to private attributes. Compliance depends on
  reviews and linting.


Implications
~~~~~~~~~~~~

- A query which implements a rule belongs to the repository. A test must ensure
  that it matches the rule of the entity.
- Rules only guard changes made through the entities. Data which already exists
  in the database is not checked when it is loaded. It must therefore be
  checked against the invariants when an entity is migrated, and corrected if
  necessary.
- The ORM mapping must preserve the private attributes and read-only
  properties.


References
----------

- Martin Fowler, `Anemic Domain Model
  <https://martinfowler.com/bliki/AnemicDomainModel.html>`_
