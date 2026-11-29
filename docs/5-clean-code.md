# 5. Práticas de Clean Code e Qualidade de Código

A base de código do **Nexus Order System** foi construída seguindo as diretrizes clássicas de *Clean Code* (Robert C. Martin) e o catálogo de *Code Smells & Refactoring* do **Refactoring Guru**.

---

## 5.1 Comprovação das Práticas de Clean Code no Código

### 1. Nomes Claros e Intencionais
Os identificadores expressam intenção de negócio diretamente, evitando abreviações crípticas ou tipos húngaros:
```python
# Trecho de src/nexus/domain/states.py
class PendingPaymentState(OrderState):
    def ship(self, order: Order, tracking_code: str) -> None:
        raise InvalidStateTransitionError(
            "Regra violada: Impossível despachar um pedido que ainda não foi pago."
        )
```
Link: [`src/nexus/domain/states.py#L49-L52`](https://github.com/Pamorimd/nexus-order-system/blob/9c701d0/src/nexus/domain/states.py#L49-L52)

### 2. Funções Pequenas, com Responsabilidade Única e Poucos Parâmetros
Como exemplo de função pequena e coesa, o método `_to_output_dto()` concentra a conversão de uma entidade `Order` para seu DTO de saída. Parâmetros agrupados utilizam DTOs e Value Objects:
```python
# Trecho de src/nexus/application/use_cases.py
def _to_output_dto(self, order: Order) -> OrderOutputDTO:
    return OrderOutputDTO(
        order_id=order.order_id,
        customer_email=order.customer_email,
        status=order.status,
        items_subtotal=str(order.items_subtotal),
        shipping_cost=str(order.shipping_cost),
        discount=str(order.discount),
        final_total=str(order.final_total),
        transaction_id=order.transaction_id,
        tracking_code=order.tracking_code,
        cancellation_reason=order.cancellation_reason,
    )
```
Link: [`src/nexus/application/use_cases.py#L92-L104`](https://github.com/Pamorimd/nexus-order-system/blob/9c701d0/src/nexus/application/use_cases.py#L92-L104)

### 3. Ausência de Duplicação Relevante (DRY)
O objeto de valor `Money` concentra regras monetárias: quantização e validação de valores na construção, além de operações que verificam a compatibilidade entre moedas:
```python
# Trecho de src/nexus/domain/value_objects.py
def _ensure_same_currency(self, other: Money) -> None:
    if self.currency != other.currency:
        raise CurrencyMismatchError(
            f"Incompatibilidade de moedas: {self.currency} vs {other.currency}"
        )
```
Link: [`src/nexus/domain/value_objects.py#L82-L86`](https://github.com/Pamorimd/nexus-order-system/blob/9c701d0/src/nexus/domain/value_objects.py#L82-L86)

### 4. Baixo Acoplamento e Alta Coesão
O `ProcessPaymentUseCase` concentra a orquestração do fluxo de pagamento: recupera o pedido, solicita à fábrica a criação do gateway, monta a requisição e delega a cobrança ao método `gateway.process_payment()`. A operação é definida pelo contrato `PaymentGatewayPort`, mantendo os detalhes da integração externa fora do caso de uso. A criação do adaptador, por sua vez, é delegada à `PaymentGatewayFactory`.

Link: [`src/nexus/application/use_cases.py#L126-L141`](https://github.com/Pamorimd/nexus-order-system/blob/9c701d0/src/nexus/application/use_cases.py#L126-L141)

Link: [`src/nexus/domain/ports.py#L67-L75`](https://github.com/Pamorimd/nexus-order-system/blob/9c701d0/src/nexus/domain/ports.py#L67-L75)

### 5. Comentários com Propósito
O código prioriza identificadores e estruturas autoexplicativas. Comentários são utilizados pontualmente para organizar etapas do fluxo, indicar padrões aplicados e esclarecer decisões técnicas ou comportamentos não triviais:
```python
# Trecho de src/nexus/resilience/circuit_breaker.py
# Qualquer falha durante recuperação em HALF_OPEN reabre imediatamente o circuito
if current_state == CircuitState.HALF_OPEN:
    self._transition_to(CircuitState.OPEN)
```
Link: [`src/nexus/resilience/circuit_breaker.py#L78-L80`](https://github.com/Pamorimd/nexus-order-system/blob/9c701d0/src/nexus/resilience/circuit_breaker.py#L78-L80)

### 6. Tratamento de Erro Explícito
Substituição de códigos de erro numéricos ou retorno de `None` por exceções de domínio ricas e tipadas:
```python
# Trecho de src/nexus/domain/exceptions.py
class DomainError(Exception):
    """Exceção base para todos os erros de negócio do domínio."""


class InvalidStateTransitionError(DomainError):
    """Lançada ao tentar realizar uma transição ilegal no ciclo de vida do pedido."""
```
Link: [`src/nexus/domain/exceptions.py#L8-L29`](https://github.com/Pamorimd/nexus-order-system/blob/9c701d0/src/nexus/domain/exceptions.py#L8-L29)

---

## 5.2 Code Smells Removidos (Catálogo Refactoring Guru)

| Code Smell Identificado | Onde Estaria Sem Refatoração | Técnica de Refatoração Aplicada | Resultado Obtido |
| :--- | :--- | :--- | :--- |
| **Primitive Obsession** | Usar números `float` puros para valores monetários e `str` para status. | *Replace Data Value with Object* (Criação de `Money` e `OrderStatus`). | Eliminação de erros de arredondamento de ponto flutuante e validação garantida na instanciação. |
| **Switch Statements** | Condicionais `if/elif` extensas para verificar status do pedido ou transportadoras. | *Replace Conditional with Polymorphism* (Padrões **State** e **Strategy**). | Cada estado/algoritmo encapsula suas regras em classes polimórficas independentes. |
| **Long Method** | Um único método de checkout calculando frete, itens, chamando banco e gateway. | *Extract Method* e divisão em Casos de Uso na camada de aplicação. | Responsabilidades separadas entre casos de uso e operações específicas, reduzindo a concentração de etapas distintas em um único método. |

---

## 5.3 Linter e Formatador (Ruff)

Conforme exigido pelo enunciado para projetos em Python, utilizamos o **Ruff** (`ruff check` e `ruff format`), com o arquivo `pyproject.toml` versionado no repositório.

### Regras Habilitadas no `pyproject.toml`:
* `E`, `W`: Erros e avisos de estilo PEP 8 (*pycodestyle*).
* `F`: Detecção de bugs e variáveis não utilizadas (*pyflakes*).
* `I`: Ordenação e organização automática de imports (*isort*).
* `N`: Convenções de nomenclatura PEP 8 (*pep8-naming*).
* `UP`: Atualização para sintaxe moderna do Python 3.10+ (*pyupgrade*).
* `B`: Boas práticas e prevenção de armadilhas (*flake8-bugbear*).
* `C4`: Otimização de compreensões de lista/dicionário (*flake8-comprehensions*).
* `SIM`: Simplificação de código redundante (*flake8-simplify*).

### Comandos de Execução:
```bash
# 1. Verificação estática de regras e bugs
ruff check .

# 2. Verificação de conformidade de formatação
ruff format . --check
```

---

## 5.4 Testes Automatizados e Cobertura

O repositório possui uma suíte com **44 testes automatizados** cobrindo entidades, objetos de valor, padrões GoF, resiliência e casos de uso.

### Como Executar os Testes:
```bash
# Execução via Pytest (utilizado no CI do GitHub Actions):
pytest -v

# Ou via módulo unittest, incluído na biblioteca padrão do Python:
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

### Resumo da Cobertura de Testes:
* `tests/test_domain_entities.py`: Invariantes de `Order`, cálculos e precisão decimal de `Money`.
* `tests/test_gof_strategy.py`: Estratégias de frete (Sedex, PAC, Express) e descontos.
* `tests/test_gof_state.py`: Transições válidas e bloqueio de transições ilegais do ciclo de vida.
* `tests/test_gof_factory.py`: Instanciação dinâmica de gateways pela fábrica.
* `tests/test_solid_principles.py`: Prova formal unitária de SRP, OCP, LSP, ISP e DIP.
* `tests/test_resilience_circuit_breaker.py`: Estados do Circuit Breaker, fail-fast e retries com backoff.
* `tests/test_memory_repo.py`: Persistência básica e acesso concorrente ao repositório em memória (`RLock`).
* `tests/test_use_cases.py`: Fluxos completos de criação, pagamento, despacho e cancelamento.
