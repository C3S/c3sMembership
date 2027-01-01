.. _adr-4:

================================================
ADR-4: Structure the Code by Layer and Component
================================================


:Status: Accepted
:Date: 2027-01-01


Context
-------

:ref:`adr-2` divides the application into layers. The application also consists
of business components such as membership, shares and dues. These depend on
each other as well. Without rules for these dependencies the components become
entangled even if the layers are separated properly.

Currently ``C3sMember`` holds references to its shares and dues. At the same
time shares and dues only make sense in relation to a member. The member
therefore grows with every function which is added.

Some pages and lists show data of several components together, for example a
member with their shares, dues and invitations. The rules must allow for this
without connecting the components to each other.


Decision
--------

The code is structured by layer first and by component second. Each layer of
:ref:`adr-2` is a Python package within ``c3smembership``: ``domain``,
``application``, ``persistence``, ``external_services``, ``presentation`` and
``composition``.

This decision defines the principles. The components in this record are
examples. The design chapter describes which components exist.


Business Components
~~~~~~~~~~~~~~~~~~~

A business component has the same name in every layer in which it exists. It
does not have to exist in every layer. For example::

    c3smembership/
        domain/
            membership
            dues
        application/
            membership
            dues
            member_overview
            ports
        persistence/
            membership
            dues
            member_overview
            database
        external_services/
            email
            pdf
        presentation/
            views/
                membership
                dues
                member_overview
            pagination
        composition/

The presentation layer consists of sublayers of its own, for example views,
schemas and templates. Each of them is divided by component.


Dependencies Between Components
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

- Dependencies between business components only point in one direction and do
  not form cycles. The direction is the same in all layers.
- The direction follows from the business: a component depends on another one
  if it makes no sense without it. Dues do not exist without a member, but a
  member can be described without dues. Therefore, dues refer to the member and
  the member does not know about them.
- A rule or process which involves several components belongs to a component
  which may depend on all of them. For example, every member must hold at least
  one share. This does not require the member to know its shares. The rule is
  ensured where members are admitted and shares are returned.
- If the code of two components still needs each other and the shared part
  cannot be moved to a third component, they are one component.

.. uml::
   :caption: Example of dependencies between components. An arrow means
      "depends on".

   package membership
   package shares
   package dues
   package member_overview

   shares ..> membership
   dues ..> membership
   member_overview ..> membership
   member_overview ..> shares
   member_overview ..> dues


Combining Data of Several Components
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Pages and lists which show data of several components belong to a component of
their own, such as ``member_overview`` in the example. It depends on the
components it combines and none of them depends on it. It only reads data and
contains no business rules.

- A page about a single member can call the use cases of the other components,
  for example to get the shares of a member.
- A list of many members uses a query of its own. The overview component
  defines a port for it, and its implementation in the persistence layer reads
  everything at once. The result is simple read-only data instead of entities.
  This allows for filtering, sorting and pagination across components.


Technical Packages
~~~~~~~~~~~~~~~~~~

Each layer may contain packages which do not belong to a business component,
for example the database session in the persistence layer or the pagination in
the presentation layer.

- They are named after their purpose. There is no collective package such as
  ``base``, ``common`` or ``utils``.
- They do not depend on business components. Business components may depend on
  them within the rules of the layers.
- Only business components share a name across layers. Technical packages in
  different layers are independent of each other.

``external_services`` only consists of technical packages and is divided by
technology.


Ports
~~~~~

- A port which serves one component, such as its repository, is defined in the
  application layer within this component.
- A port for a technical service which several components need, such as email,
  PDF or the clock, is defined in ``application/ports``. This is a technical
  package. Its ports must not mention business concepts: the email port accepts
  a recipient, a subject and a text, but not a member or an invoice.

The adapters implementing the ports remain in the outer layers according to
:ref:`adr-2`.


Alternatives
------------

Structure by component first and by layer second
    Keeps everything belonging to a business function in one place and makes it
    easier to separate components. This is most useful for several teams or
    largely independent components. Here most components depend on the member,
    and views, templates and database infrastructure are shared.

Structure by layer only
    Requires the least structure but does not prevent components from becoming
    entangled.

The member holds its shares and dues
    Matches the way of speaking and makes access easy: ``member.shares``. A
    rule such as the minimum of one share could be enforced by the member
    itself. However, the member depends on every component which refers to it
    and grows with each of them. If both sides know each other, neither can be
    understood or tested on its own.

Components add their data to the member page themselves
    The member page offers an extension point where other components register
    their sections. A new component then appears without changing the page.
    However, the content of the page is no longer visible in one place, and the
    order and layout have to be coordinated. It does not solve lists, which
    need to filter and sort across components. It can be introduced later
    within the overview component if there is a need for it.


Consequences
------------


Advantages
~~~~~~~~~~

- The independence of the domain model is visible at the top level and easy to
  check.
- Components which refer to the member can be added without changing it.
- It is visible in one place which data is combined for a page or list.


Disadvantages
~~~~~~~~~~~~~

- The code of a business function is spread across several directories.
- Retrieving the shares or dues of a member requires a repository instead of
  accessing an attribute. Doing so for each member of a list causes many
  database queries, which is why lists need a query of their own.
- The overview component has to be changed if a component is to be added to it
  or if data which it displays changes.
- A rule involving several components is not enforced by a single entity. Every
  process which affects it must apply it.


Implications
~~~~~~~~~~~~

- Migrated code is moved from ``business`` to ``application`` or ``domain`` and
  from ``data`` to ``persistence`` or ``domain``. The old packages are removed
  once they are empty. For this code the package shows whether it has been
  migrated. This does not apply to ``presentation``, which keeps its name.
- ``C3sMember`` is divided among the components when it is migrated. For
  example, the references to shares and dues are reversed, and data which only
  concerns the application for membership is separated from the member.
- The dependencies between components are to be checked automatically together
  with those between layers.
- The design chapter has to be aligned with this decision.
