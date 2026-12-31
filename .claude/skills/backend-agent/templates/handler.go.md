# templates/handler.go — thin HTTP adapter (hexagonal)
// Handler: parse+validate request (per OpenAPI) → call domain port → serialize response.
// No business logic here. Authz enforced before the domain call. Errors → error envelope.
// func (h *Handler) CreateTopup(c *gin.Context) {
//   req, err := bind[CreateTopupReq](c)               // validate at boundary
//   if err != nil { writeErr(c, 422, err); return }
//   idem := c.GetHeader("Idempotency-Key")            // money path → idempotent
//   res, err := h.wallet.Topup(c, principal(c), req, idem) // domain port
//   ... map domain errors → status codes; success → serialize
// }
