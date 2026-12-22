# Local data model

```mermaid
erDiagram
    MODELS ||--o{ ASSETS : identifies
    MODELS ||--o{ CHUNKS : scopes
    ASSETS ||--o{ ORDERS : has
    ORDERS ||--o{ ORDER_PARTS : uses
    PARTS ||--o{ ORDER_PARTS : supplies
    TRACES ||--o| FEEDBACK : receives
```

The catalog is a replaceable snapshot. The application opens it read-only. Each
order's asset and model must agree by composite foreign key. Traces and votes
are in a separate writable file so re-indexing never deletes reviewer data.
