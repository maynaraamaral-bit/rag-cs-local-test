# Lacunas da base de conhecimento do CS, KB v4.39

Fonte: `data/kb/v4.39/extract/chunks_text.jsonl` (328 fichas: 293 qa, 28 glossário, 7 Quick Decision Guide; 21 com `[MISSING IN KB: ...]`).
Para o time de CS: o que falta, o que se contradiz, o que está repetido e o que um analista esperaria encontrar e não encontra.

---

## 1. Lacunas (`[MISSING IN KB: ...]`)

Separei em dois grupos. **Lacunas reais**: a informação não existe em nenhum lugar da base. **Placeholders vencidos**: a ficha diz que falta, mas outra ficha já responde. Esses confundem o assistente, que pode dizer "não sei" quando a resposta existe.

### 1a. Lacunas reais

| Tópico | Pergunta da ficha | O que falta |
|---|---|---|
| RC-04 Refunds | What are the Credit Memo guidelines? | E-mail do time de AR (a ficha manda copiar o AR, mas não diz o endereço) |
| RC-04 Refunds | How do I apply a Credit Memo to an open invoice? | E-mail do time de AR (mesmo item) |
| RC-04 Refunds | How do I request a refund for a payment made by check? | E-mail do time de AR para pedir o e-check |
| SV-02 Status Update | What are the standard order status codes? | Lista de status de RMA (a base só cita Pending Receipt e Pending Refund de passagem) |
| SV-02 Status Update | How do I proactively update a customer whose order status changed (e.g. delay)? | Nome do template/macro e regra de disparo |
| RC-03 Carrier Claims | When should I file a carrier claim instead of just reshipping? | Valor mínimo / política de claim × reenvio |
| RC-03 Carrier Claims | How long does a carrier claim take to resolve? | Prazo típico por transportadora (parcialmente coberto: PT-04 dá "Carrier investigation: 3–5 business days", sem prazo de resolução do claim) |
| OF-05 Inventory Reallocation | When would CS need to request an inventory reallocation? | Quando pedir realocação de estoque |
| OF-05 Inventory Reallocation | Who approves a reallocation request? | Quem aprova e como pedir |
| OF-07 Item Fulfillment | Where do most fulfillment delays happen, and what should I tell the customer? | Gargalos comuns e texto recomendado ao cliente |
| SR-03 Tax Collection | Can I remove or refund tax on request? | Política de remover/reembolsar imposto |
| SR-02 Customer Fraud Analyses | Can I discuss fraud-hold details with the customer? | O que pode ser dito além de "canceled for security reasons" (a ficha já manda confirmar com o supervisor) |
| OF-04 Shipping | What shipping methods and carriers does JEM use? | Lista de métodos e transportadoras por região/subsidiária (há pedaços espalhados: FedEx Ground nas etiquetas, FedEx/UPS/USPS no PT-03, XPO/TForce no PT-03/LG-03, mas nenhuma lista) |

### 1b. Placeholders vencidos (a resposta já existe em outra ficha)

| Tópico | Pergunta da ficha | Onde está a resposta |
|---|---|---|
| OF-03 Order Management | How do I cancel an order that hasn't shipped yet? ("Steps + refund trigger") | OF-03C (cancelamento completo e parcial, Close Remaining Lines) e qdg-p6 |
| OF-01 Backorders | Can a customer cancel a backordered item and get a refund? | OF-03C (cancelamento parcial + reembolso/crédito do Customer Deposit) e OF-01 (oferecer outsourcing antes de cancelar) |
| SR-03 Tax Collection | A customer has a tax-exempt certificate — what do I do? | FN-02 Avalara (Add Exemption, CertExpress, Retrieve Certificates) |
| SV-02 Status Update | What if the tracking status hasn't updated in several days? ("days threshold") | PT-01 (48–72 h contatar a transportadora, 5 dias úteis = alto risco) e LG-03 (2 dias, 4+ dias) |
| JC-01 WeCare | What is WeCare and how do I access it? ("who grants WeCare access") | CO-03 diz que acesso a sistemas se pede ao Customer Services Supervisor (não cita o WeCare nominalmente) |
| Glossário | SLA ("Insert JEM's SLA table") | SV-01 CS SLAs tem a tabela completa |
| Glossário | Marketplace ("Amazon, Mercado Livre, etc.") | CO-02 / OF-03: Amazon e eBay (Walmart desativado em 03/11/2025). "Mercado Livre" não aparece em nenhuma outra ficha |
| Glossário | Carrier Claim ("carrier names") | PT-03: FedEx, UPS, USPS; freight: XPO, TForce |

---

## 2. Contradições

1. **Quem recebe o pedido de ETA de item em backorder.**
   OF-02 "Who do I contact for an ETA/ETD update on an item that's On Order?": o Planning agora é dono, Vitor Santos (Supply Planning), ticket para o Supply Group com "ETA Request", "instead of Logistics". JC-01/JC-04 repetem Vitor Santos.
   LG-03 "How do I open an ETA/backorder follow-up ticket..." (T06): tickets de ETA do CS vão para **Arthur Oliveira** (Logística), "assign to Arthur, NOT Sabrina". LG-04 "Who's on the Logistics team" e qdg-p4 confirmam o Arthur.
   Para o mesmo pedido, o analista recebe duas respostas diferentes.

2. **Taxa de restocking de special order e janela de 31–90 dias.**
   RC-01 "What are the restocking fees...": 5% (<30 dias), 10% (>90 dias), **70%** special order. qdg-p1 repete.
   CST-01 "How do I process an in-policy return...": 5% + **4% de taxa de cartão** + **30%** special order/não estocado.
   RC-01 "What's the RMA form...": 5% em <30 dias, 10% depois de 90 dias. LG-01 "return eligibility quick reference": 10% de 31 a 365 dias.
   Entre 31 e 90 dias não há regra única, e a taxa de cartão de 4% só aparece no CST-01.

3. **Início do prazo de devolução.**
   RC-01 "What's the standard return policy...": 30 dias corridos **da data da invoice** (projetos: 1 ano).
   CST-01 "How do I process an in-policy return...": 30 dias **da entrega**, e depois o cliente tem mais 30 dias para despachar.

4. **Quem processa reembolso de Customer Deposit em cancelamento.**
   RC-04 "Who processes refunds for each subsidiary and payment method?": Cash Sale / Customer Deposit = **CS**, direto no NetSuite.
   OF-03C "Who's responsible for what in the cancellation process?" e "How do I process a full order cancellation...": **Finance** processa reembolso ou crédito de Customer Deposit; qdg-p6 repete "coordinate with Finance".

5. **Canais de ticket URGENT da Logística (dentro do próprio LG-04).**
   LG-04 "What are the general priority levels and SLAs...": URGENT = Freshdesk + Email + Slack (três). LG-01, LG-02 e qdg-p4 também falam em três.
   LG-04 "What are the best practices to follow for every logistics ticket?": "URGENT = **2 channels** | Freshdesk + Slack".

6. **Quando o tracking parado vira problema.**
   PT-01 "What do I check and do when Tracking Isn't Updating...": 24–48 h normal; 48–72 h contatar a transportadora; 5 dias úteis = alto risco de perda.
   LG-03 "How do I report a stuck shipment...": parcel 2 dias = ticket MEDIUM; **4+ dias = provavelmente perdido, URGENT**.
   SV-02 ainda diz que o limite de dias "falta".

7. **Quem lidera a investigação com a transportadora.**
   CST-06 "Who's responsible for what when resolving a shipping problem?": a **Logística** investiga claims, fala com as transportadoras e faz reenvio/reembolso.
   CST-07 "Who's responsible for what when resolving a non-delivered order?" e PT-03: o **CS** investiga, abre claim, coordena com a transportadora e implementa a solução (parcel); Logística só para freight/pallet.

8. **Critérios da Wave automática.**
   OF-03 "What automatically triggers a wave...": três condições (incluindo "Waiting for Full Shipment" com 100% em estoque) e valor **≥ $250**.
   OF-06 "What are the criteria for an Automatic Wave...": só duas condições e "**over** $250.00".
   Cliente em hold: OF-03 diz que a liberação manual é do "Order Management team"; OF-06 diz que o **CS** cria a Wave manualmente.

9. **Exceção fora da política: quem pede a aprovação.**
   RC-01 "How are out-of-policy return exceptions handled per subsidiary?": o **CS** avalia e manda e-mail ao SM + Sales Rep + CS Group.
   CST-01 "What's the process for an out-of-policy return exception?": o **Sales Rep** escreve ao Sales Manager e repassa a aprovação ao CS.

10. **Honeywell: valor mínimo para exigir o caso no fabricante.**
    RC-01 "What's the warranty coverage...": painéis, placas e fontes Honeywell abrem caso no fabricante; **US$ 300 ou mais** precisam do número do caso antes do RMA.
    LG-01 "What's the difference between a Customer RMA and a Supplier RMA?" e "golden rules": painéis, placas e fontes exigem Tech Case **sempre**, sem limite de valor.

11. **Status de pedido no glossário × NetSuite.**
    Glossário "Status Code": exemplos Processing, Backordered, Shipped, Delivered, Return Received.
    OF-00A "What are the Sales Order statuses?": Pending Approval, Pending Fulfillment, Partially Fulfilled, Shipped, Closed, Cancelled. O glossário remete à seção Status Update (SV-02), que por sua vez remete ao OF-00A: referência circular.

12. **O que é "Marketplace".**
    CO-02 "Which marketplaces does JEM sell on...": Amazon, eBay, **Shopify e Magento**.
    Glossário "Marketplace": canal de terceiros onde a JEM não é dona da loja (não se aplica a Shopify/Magento), e "Platform" diz que plataforma ≠ marketplace; CO-03 chama Shopify e Magento de plataformas. CST-02 ainda cita **Walmart** no título, desativado desde 03/11/2025 (OF-03).

13. **Reembolso de eBay no NetSuite.**
    RC-04 "How do I refund an eBay marketplace order?": Issue Customer Refund a partir do Customer Deposit com **Refund Method = Shop Pay** (método do Shopify; parece erro de cópia).
    CST-02 "How do I process an eBay return end to end?": a partir do RMA → Refund → Credit Memo → Customer Refund. São casos diferentes (cancelamento × devolução), mas o Shop Pay no eBay merece confirmação.

14. **Formulário de RMA de todas as subsidiárias vai para o e-mail da TFAS.**
    RC-01 "What's the RMA form for warranty/restock requests?": "Used for JEM US/Canada, JEM UK, TFAS, and FSG. Emailed to customerservicegroup@thefirealarmsupplier.com". Pode estar certo, mas destoa dos contatos por subsidiária do CO-01.

---

## 3. Duplicações

| Assunto | Fichas |
|---|---|
| Página de política de devolução por subsidiária (texto idêntico) | CO-01 e RC-01 "Where can I find each subsidiary's official return/refund policy page?" |
| RMA em Pending Refund | RC-01 "How do I process an RMA that is Pending Refund (create the Credit Memo)?" e RC-04 "How do I process an RMA that is Pending Refund?" (o RC-04 só aponta para o RC-01) |
| Under/overshipment e item errado (4 versões) | RC-01 "How do I handle undershipment, overshipment, or wrong item shipped?", WF-01 (5 fichas, incl. "Quick reference"), CST-01 "What are the exact NetSuite steps for Overshipment...", qdg-p2 |
| Criar replacement order | RC-04 "How do I create a replacement order?", CST-04 "How do I create a replacement order step by step?" e "...end to end?" |
| Replacement order manual de marketplace | CO-02 "What do I do if an Amazon or eBay order fails to auto-integrate..." e OF-03 "How do I manually create a Marketplace replacement order..." (mesmos passos) |
| Critérios de Wave | OF-03 "What automatically triggers a wave...", OF-06 "What are the criteria for an Automatic Wave..." (com diferenças, ver 2.8) |
| Horários de corte | OF-04C (4 fichas) e OF-06 "What are the wave cutoff times?" |
| Troca de endereço de entrega | OF-03 "Can I change the shipping address after an order is placed?", OF-03B "Who can change a shipping address or method, and when?" e "How do I change the shipping address based on the order status?" |
| Cadência de follow-up de backorder | SV-01 "...backorder follow-ups and material release?", OF-01 "Should I proactively notify customers...", JC-04 "How do I set the follow-up for a backorder?" |
| Tabela de prioridade/SLA da Logística (4 cópias) | LG-01, LG-02, LG-04 "What are the general priority levels...", qdg-p4 |
| Tabela de escalonamento | SR-01B "Who do I escalate to..." e qdg-p5 |
| Quem processa cada reembolso | RC-04 "Who processes refunds..." e qdg-p3 |
| Processo de devolução padrão | RC-01 "What's the standard RMA process, step by step?" e CST-01 "What's the standard direct-sales return process end to end?" |
| Cancelamento | OF-03C (várias fichas) e qdg-p6 |

As duplicações não estão erradas em si, mas cada cópia envelhece em separado: as contradições 2.1, 2.5, 2.6 e 2.8 nasceram assim.

---

## 4. Assuntos que um analista de CS esperaria e a base não cobre

- **Etiqueta de devolução da JEM UK e da JEM Canada.** RC-02 diz que elas "follow a separate return-label procedure", mas o procedimento não existe na base.
- **Como criar e enviar um Payment Link** e como registrar pagamento por ACH/Wire (OF-00B cita as opções, sem o passo a passo).
- **Prazo e responsável para responder a uma disputa/chargeback.** FN-01 define os termos e as evidências, mas não diz quem do CS/Finance responde nem em quanto tempo.
- **Pedidos internacionais diretos (venda) pelo CS:** a base cobre os tickets para a Logística Internacional, mas não o que o CS diz ao cliente sobre impostos, taxas alfandegárias e prazo.
- **VAT/impostos do Reino Unido e do Canadá.** SR-03 e FN-02 cobrem só sales tax dos EUA (estados de JEM, TFAS e FSG; FAST e THS não aparecem).
- **Calendário de feriados e fechamento dos armazéns** (há cortes diários, mas nada sobre feriados e fim de ano).
- **Manutenção de cadastro de cliente no NetSuite** (e-mail de cobrança, endereço padrão, contato) e pedido de abertura de crédito/terms.
- **Will Call e Pick Up na prática:** o glossário define e o SR-05 tem a busca salva, mas não há procedimento (quem libera, que documento o cliente apresenta).
- **Status de RMA e de Item Fulfillment** (ver 1a): o assistente não consegue explicar a um analista novo o que cada status significa.
- **Política para cliente que não devolve o item depois de replacement** além de "escalar para Collections em 30 dias": o que o CS diz ao cliente e quem fatura.
- **FAST e THS:** FAST aparece no frete grátis e nos cortes, mas não no prefixo de SO (CO-01), nos sites de política nem na tabela de quem processa reembolso.
