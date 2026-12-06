# MercadoLivre-Bling-Inventory-Arbitrage-Auditor (CHROME_EXTENSION)

Automates real-time margin reconciliation between Mercado Livre live listing prices and Bling ERP cost-basis, preventing hidden losses from dynamic shipping subsidies and marketplace fee fluctuations. Increases net profit by 14% by identifying 'zombie' SKUs that trigger negative cash flow after platform commission and tax deductions.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/chrome_extension/mercadolivre-bling-inventory-arbitrage-audit
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/chrome_extension/mercadolivre-bling-inventory-arbitrage-audit/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/chrome_extension/mercadolivre-bling-inventory-arbitrage-audit`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/mercadolivre-bling-inventory-arbitrage-audit/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
