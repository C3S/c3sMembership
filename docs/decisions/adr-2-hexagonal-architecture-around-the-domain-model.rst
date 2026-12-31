.. _adr-2:

=====================================================
ADR-2: Hexagonal Architecture Around the Domain Model
=====================================================


:Status: Accepted
:Date: 2026-12-31


Context
-------

The application has a presentation, a business and a data layer. The business
layer depends on the data layer. Most of the application does not have an
independent domain model. Instead, the SQLAlchemy classes in ``data/model``
take on that role.

This causes several problems:

- Business logic depends on the database and is hard to test in isolation.
- Business logic is spread across views, repositories and SQLAlchemy classes.
- Rules are implemented more than once. For example, there are three
  implementations of whether someone is a member at a given date.
- There is no defined place for the access to external services such as email,
  GnuPG or LaTeX.


Decision
--------

The application follows the ideas of `hexagonal architecture
<https://alistair.cockburn.us/hexagonal-architecture/>`_ and `clean architecture
<https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html>`_.
The domain model forms the core. Dependencies in the source code only point
towards it.

This decision describes the logical structure: the responsibilities and their
dependencies. It does not define how the code is arranged in directories.

.. uml::
   :caption: The layers from the user (left) to the infrastructure (right).
      Between the layers an arrow means "depends on" in the source code.

   left to right direction
   skinparam shadowing false
   skinparam nodesep 30
   skinparam ranksep 45

   ' outside
   actor Users as users
   database Database as db
   rectangle "Mail server\nGnuPG\nLaTeX, PDFtk" as ext

   ' layers
   rectangle Composition as composition #E6E6E6 {
     rectangle "**Presentation**\n\nviews\nforms\ntemplates" as presentation #CFE2F3
     rectangle Application as application #FFF2CC {
       rectangle "use cases" as uc #FFFFFF
       rectangle "**Domain**\n\nentities\ndomain services" as domain #F4CCCC
       rectangle ports #FFFFFF;line.dashed
     }
     rectangle "**Persistence**\n\nrepositories\nORM mapping" as persistence #D5E8D0
     rectangle "**External Services**\n\nemail\nencryption\nPDF" as external_services #FBE0C3
   }

   ' dependencies, "a <-- b" keeps a on the left although b depends on a
   presentation --> uc : uses
   presentation --> domain
   uc --> domain
   uc --> ports : calls
   domain <-- ports
   ports <|.. persistence : implements
   ports <|.. external_services : implements
   domain <-- persistence
   domain <-- external_services

   ' access from and to the outside
   users --> presentation
   persistence --> db
   external_services --> ext

The domain layer is drawn within the application layer because it is the core
which the application layer surrounds. It is a layer of its own and does not
know the application layer.

Ports are drawn with a dashed border because they are interfaces without an
implementation. The use cases call them, the persistence and external services
layers implement them. Neither side knows the other.

Each layer may only depend on what is listed for it:

.. list-table::
   :header-rows: 1
   :widths: 20 50 30

   * - Layer
     - Responsibility
     - May depend on
   * - Domain
     - The domain model consisting of entities and domain services.
     - Nothing, neither another layer nor a framework
   * - Application
     - Use cases. Defines interfaces, called ports, for everything it needs
       from the outside.
     - Domain
   * - Persistence
     - Outgoing adapter. Implements the ports for storing and querying data
       using SQLAlchemy.
     - Domain, ports of the application layer
   * - External Services
     - Outgoing adapter. Implements the ports for all other external systems,
       such as email, GnuPG, LaTeX, PDFtk and the invoice archive.
     - Domain, ports of the application layer
   * - Presentation
     - Incoming adapter. Contains routes, views, forms and templates. Calls the
       use cases and displays their results.
     - Domain (read-only), use cases of the application layer
   * - Composition
     - Composition root. Creates the adapters and passes them to the use cases
       at startup. Does not contain routes or other web configuration.
     - All layers

Read-only means that the presentation layer may read entities in order to
display them but must not change them. Entities are only changed through the use
cases of the application layer.


Alternatives
------------

Keep the three layers
    Requires no change but business logic stays dependent on the database.

Keep the terms business and data
    Avoids renaming but blurs the boundaries. Business rules belong to the
    domain layer and not to the layer containing the use cases. The term data
    suggests the data structures, which are part of the domain layer as well.

Place the adapters for external services in the persistence layer
    Avoids a layer but mixes database access with unrelated technologies.

Keep the composition root in the presentation layer
    This is the current state in ``presentation/configuration``. It requires an
    exception from the rule that the presentation layer does not access the
    persistence layer.

Keep the entities within the business layer
    This is how the general assembly is implemented. Entities refer to each
    other across business areas, for example an invitation refers to a member.
    A separate layer makes these shared concepts visible and allows for a
    simple rule: the domain layer does not depend on any other layer.


Consequences
------------


Advantages
~~~~~~~~~~

- Entities and use cases can be tested without a database or web framework.
- Business logic is no longer spread across views, repositories and SQLAlchemy
  classes.
- The database access can be changed without changing the business logic.


Disadvantages
~~~~~~~~~~~~~

- Ports and their composition require additional code.
- Simple functions pass through more layers than before.
- Old and new structures exist side by side during the migration. Until it is
  finished some code violates the rules.


Implications
~~~~~~~~~~~~

- The structure applies to all business areas, including simple ones.
- New code must follow the structure. Existing code is migrated one business
  area at a time, starting with the general assembly.
- Old and new code may call each other during the migration. The domain and
  application layers do not import old code. They receive old objects such as
  members as parameters or through ports. Exceptions are listed and removed step
  by step.
- Command and query handlers or event listeners are not introduced. They can be
  added if there is a need for them.
- The rules are to be checked automatically with tools like `import-linter
  <https://import-linter.readthedocs.io/en/stable/>`_. Existing violations are
  listed as exceptions and reduced step by step.


References
----------

- Alistair Cockburn, `Hexagonal Architecture
  <https://alistair.cockburn.us/hexagonal-architecture/>`_
- Robert C. Martin, `The Clean Architecture
  <https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html>`_
- `Import Linter <https://import-linter.readthedocs.io/en/stable/>`_
