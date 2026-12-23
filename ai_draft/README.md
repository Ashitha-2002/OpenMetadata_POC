# AI ontology draft test (Nova Micro)

Generated on 2026-12-23 against the local OpenMetadata 2.1.2 server.
**Nothing was saved or applied on the server.** This folder is the only copy of the draft.

## Request
`POST http://localhost:8585/api/v1/ontology/ai/drafts`
Headers: `Authorization: Bearer <token>` (demo admin login), `Content-Type: application/json`
Body: see `draft_request.json`

```json
{
  "glossary": "Retail Business Glossary",
  "changeSetName": "ai_draft_outlet_distributor",
  "displayName": "AI draft: outlet and distributor",
  "description": "Test draft, not applied.",
  "domainDescription": "Retail distribution. Outlets place orders with distributors. Orders contain products. A distributor supplies many outlets.",
  "maxConcepts": 6
}
```

## Response
Full response: `draft_response.json` (HTTP 200, 5.8 seconds, one model call).
Model: `apac.amazon.nova-micro-v1:0` (server setting `LLM_OPENAI_MODEL_ID`, provider `openai` through the LiteLLM proxy).
The draft is a change set in state `DRAFT` with 6 operations, all `CREATE_TERM`.

| Term | Parent | Confidence | Description | Rationale |
|---|---|---|---|---|
| Retail Business | (top level) | 0.95 | Retail distribution. Outlets place orders with distributors. Orders contain products. A distributor supplies many outlets. | Central concept encompassing the entire retail distribution process. |
| Retail Outlet | Retail Business | 0.9 | A store or shop that sells goods directly to consumers. | A fundamental part of the retail business, where products are sold to end customers. |
| Distributor | Retail Business | 0.85 | A company that supplies products to retail outlets. | Acts as an intermediary between manufacturers and retail outlets. |
| Order | Retail Business | 0.8 | A request from a retail outlet to a distributor for products. | A key transaction in the retail supply chain. |
| Product | Order | 0.75 | An item that is manufactured or grown to be sold to consumers. | The core item being ordered and distributed in the retail business. |
| Supply Chain | Retail Business | 0.7 | The flow of goods from manufacturers to distributors to retail outlets. | Encompasses the entire process from manufacturing to retail sales. |

## Notes
- Product sits under Order, which is a modelling error to fix at review.
- The top term reuses the input sentence as its description.
- The draft contains terms only: no relationships, properties, axioms or bindings.
- To use it: save the `draft` object with `POST /api/v1/ontologyChangeSets`, review, then apply with an edit lock.

## Saved on the server (2026-12-23)
The draft was saved as an ontology change set. It has **not been applied**.
- Change set id: `ba24a4c4-3974-4a97-be0f-61aa4c3b2781`
- Name: `ai_draft_outlet_distributor`, state `DRAFT`, 6 `CREATE_TERM` operations
- Read it: `GET /api/v1/ontologyChangeSets/ba24a4c4-3974-4a97-be0f-61aa4c3b2781`
- Server reply saved in `changeset_saved.json`
- Edit operations: `PUT /api/v1/ontologyChangeSets/{id}/operations`
- Apply (needs an edit lock): `POST /api/v1/ontologyChangeSets/{id}/apply`
- Throw away: `POST /api/v1/ontologyChangeSets/{id}/discard`
