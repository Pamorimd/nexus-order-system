# 2. Atributos de Qualidade (ISO/IEC 25010:2023)

Em conformidade com o Capítulo 2 (seção 2.3) do livro da disciplina e com a norma internacional **ISO/IEC 25010:2023 (Systems and software Quality Requirements and Evaluation)**, selecionamos os três atributos de qualidade fundamentais para o sucesso do Nexus Order System, seguidos pelo trade-off conscientemente assumido.

---

## 2.1 Os Três Atributos de Qualidade Mais Importantes

### 1. Confiabilidade / Tolerância a Falhas (*Fault Tolerance* - ISO/IEC 25010:2023 §4.2.4)

* **Por que este atributo e não outro:** O sistema foi estruturado para integrar gateways de pagamento e serviços externos, cujas falhas de comunicação podem aumentar a latência ou comprometer o fluxo de checkout. A camada de resiliência busca impedir que falhas repetidas nessas dependências se propaguem para o restante da aplicação.
* **Decisão de Arquitetura que o atende:** Adoção do Padrão Transversal de Resiliência com *Circuit Breaker* e *Retry com Exponential Backoff*, formalizado na decisão [ADR-0006](../adrs/0006-resiliencia-circuit-breaker-e-retries-gateway.md).
* **Medida Observável:**
  * Abertura do circuito após 3 falhas consecutivas, conforme o valor padrão de `failure_threshold`.
  * Enquanto o circuito está em `OPEN`, novas chamadas são rejeitadas por `before_call()` com `CircuitBreakerOpenError`, sem iniciar outra chamada ao serviço externo.
* **Comprovação no Código:**

  ```python
  # Trecho de src/nexus/resilience/circuit_breaker.py
  def before_call(self) -> None:
      current_state = self.state
      if current_state == CircuitState.OPEN:
          raise CircuitBreakerOpenError(
              f"Circuito ABERTO: Serviço externo indisponível temporariamente "
              f"(aguardando recuperação de {self.recovery_timeout_seconds}s)."
          )
  ```

  Links: [`circuit_breaker.py#L28-L36`](https://github.com/Pamorimd/nexus-order-system/blob/9c701d0/src/nexus/resilience/circuit_breaker.py#L28-L36) (configuração padrão); [`circuit_breaker.py#L54-L61`](https://github.com/Pamorimd/nexus-order-system/blob/9c701d0/src/nexus/resilience/circuit_breaker.py#L54-L61) (rejeição de chamadas); [`circuit_breaker.py#L63-L85`](https://github.com/Pamorimd/nexus-order-system/blob/9c701d0/src/nexus/resilience/circuit_breaker.py#L63-L85) (contagem e abertura do circuito).

---

### 2. Manutenibilidade / Modificabilidade (*Modifiability* - ISO/IEC 25010:2023 §4.2.7)

* **Por que este atributo e não outro:** Sistemas de e-commerce precisam adaptar-se com rapidez a novas operadoras logísticas (ex: transportadoras regionais, entregas no mesmo dia), novos provedores bancários (ex: carteiras digitais, criptomoedas) e novas campanhas promocionais sem riscos de regressão no núcleo estável de checkout.
* **Decisão de Arquitetura que o atende:** Organização interna em Arquitetura Hexagonal (*Ports & Adapters*), formalizada no [ADR-0002](../adrs/0002-organizacao-interna-arquitetura-hexagonal.md), e utilização do padrão GoF *Strategy* para organizar algoritmos intercambiáveis de frete e desconto.
* **Medida Observável:** O domínio define um contrato comum para as estratégias de frete, atualmente atendido por três implementações. A inclusão de uma nova estratégia exige implementar esse contrato e registrá-la no dicionário mantido por `CreateOrderUseCase`.
* **Comprovação no Código:**

  ```python
  # Trecho de src/nexus/domain/strategies.py
  class ShippingStrategy(ABC):
      @abstractmethod
      def calculate(
          self, origin_cep: str, destination_cep: str, total_weight_kg: float
      ) -> Money:
          """Calcula o valor do frete."""
  ```

  Links: [`strategies.py#L16-L32`](https://github.com/Pamorimd/nexus-order-system/blob/9c701d0/src/nexus/domain/strategies.py#L16-L32) (contrato da estratégia); [`use_cases.py#L35-L41`](https://github.com/Pamorimd/nexus-order-system/blob/9c701d0/src/nexus/application/use_cases.py#L35-L41) (registro das implementações).

---

### 3. Eficiência de Desempenho / Comportamento Temporal (*Time Behaviour* - ISO/IEC 25010:2023 §4.2.2)

* **Por que este atributo e não outro:** A latência na confirmação de etapas de checkout pode afetar a experiência do usuário. Por isso, operações internas de validação, cálculo de descontos, agregação e transições de estado devem evitar processamento desnecessário e chamadas remotas entre serviços.
* **Decisão de Arquitetura que o atende:** Escolha do estilo Monolito Modular e repositório desacoplado em memória/banco local, formalizados no [ADR-0001](../adrs/0001-estrutura-macro-monolito-modular.md) e [ADR-0003](../adrs/0003-persistencia-dados-repositorio.md).
* **Medida Observável:** O `CreateOrderUseCase` executa as etapas de criação e tarifação do pedido em um fluxo síncrono dentro da aplicação. Não foi realizado benchmark isolado dessas operações; portanto, não há uma meta quantitativa de latência validada.
* **Comprovação no Código:**

  ```python
  # Trecho de src/nexus/application/use_cases.py
  def execute(self, input_dto: CreateOrderInputDTO) -> OrderOutputDTO:
      # Execução síncrona direta em memória sem saltos de rede entre serviços
      ...
  ```

  Link: [`src/nexus/application/use_cases.py#L43-L90`](https://github.com/Pamorimd/nexus-order-system/blob/9c701d0/src/nexus/application/use_cases.py#L43-L90)

---

## 2.2 Trade-off Assumido (Livro, Seção 2.4)

> **O que pioramos de propósito para ganhar esses atributos:**

Para atingir **Manutenibilidade** e **Tolerância a Falhas**, decidimos deliberadamente **aumentar a complexidade estrutural inicial do código e o número de classes e indireções**.

Em um script procedural simples (ou num CRUD tradicional), o cálculo de frete e o envio de pagamento seriam feitos em uma única função linear com condicionais `if/else`. Para obter baixo acoplamento e resiliência, introduzimos:

* Portas abstratas (`PaymentGatewayPort`, `OrderRepositoryPort`);
* Múltiplas classes de adaptadores (`PixPaymentGateway`, `CreditCardPaymentGateway`, `BoletoPaymentGateway`);
* Fábrica de instanciação (`PaymentGatewayFactory`);
* Máquina de estados polimórfica (`OrderState`, `PendingPaymentState`, `PaidState`, `ShippedState`);
* Decoradores de resiliência interceptando as chamadas (`ResilientPaymentGateway`).

**Conclusão do Trade-off:** Sacrificamos a "simplicidade visual imediata" de um código de arquivo único em favor de robustez técnica, capacidade de extensão sem quebras (OCP) e redução do risco de que instabilidades em serviços externos comprometam o fluxo de pedidos.