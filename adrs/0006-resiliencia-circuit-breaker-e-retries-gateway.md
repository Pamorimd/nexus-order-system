# ADR 0006: Aplicação de Resiliência aos Gateways Externos

## Status

Aceito. Este ADR complementa e substitui a abordagem de integração síncrona sem proteção descrita no [ADR-0005](0005-integracao-sincrona-gateway-pagamento.md).

## Contexto

A integração síncrona com serviços externos de pagamento expõe o sistema a falhas de comunicação, indisponibilidade e aumento de latência. Uma dependência externa instável pode prolongar o processamento das operações e comprometer o fluxo de checkout.

Era necessário proteger as chamadas aos gateways sem transferir essa responsabilidade para os casos de uso ou acoplar a camada de domínio a mecanismos específicos de infraestrutura.

## Decisão

Adotamos uma camada de resiliência no adaptador de pagamento, combinando Circuit Breaker, Retry com Exponential Backoff e Timeout.

A implementação está organizada no pacote `src/nexus/resilience/`:

1. **Circuit Breaker:** a classe `CircuitBreaker` controla os estados `CLOSED`, `OPEN` e `HALF_OPEN`. Por padrão, o circuito abre após 3 falhas consecutivas, aguarda 10 segundos antes de permitir uma chamada de recuperação e exige 2 sucessos consecutivos em `HALF_OPEN` para retornar a `CLOSED`.

2. **Retry com Exponential Backoff:** a função `execute_with_retry` permite até 3 tentativas por padrão. No processamento de pagamentos, o gateway configura intervalo inicial de 0,02 segundo e fator de crescimento de 1,5. O mecanismo trata exceções transitórias configuradas, evitando repetir indiscriminadamente falhas que não são recuperáveis.

3. **Timeout:** a função `execute_with_timeout` limita o tempo de espera de cada chamada externa. O `ResilientPaymentGateway` utiliza 5 segundos por tentativa como configuração padrão.

4. **Integração com o gateway:** a classe `ResilientPaymentGateway` envolve uma implementação de `PaymentGatewayPort`, aplicando os mecanismos de proteção às operações de pagamento e estorno sem exigir que os casos de uso conheçam os detalhes de resiliência.

## Alternativas Consideradas e Motivos de Descarte

1. **Tratamento de falhas diretamente nos casos de uso:**
   - Motivo do descarte: misturaria regras de aplicação com preocupações de comunicação externa, aumentando o acoplamento e contrariando a separação de responsabilidades.

2. **Bibliotecas externas de resiliência:**
   - Motivo do descarte: optamos por implementar os mecanismos no pacote `nexus.resilience`, evitando dependências adicionais em produção e mantendo a implementação explícita e verificável.

## Consequências

### Positivas

- **Fail-fast:** quando o circuito está `OPEN`, novas chamadas são rejeitadas imediatamente com `CircuitBreakerOpenError`.
- **Recuperação controlada:** após o período de recuperação, o circuito passa para `HALF_OPEN` e avalia novas chamadas antes de voltar ao estado normal.
- **Tolerância a falhas transitórias:** o Retry permite novas tentativas com intervalos crescentes entre chamadas.
- **Limitação do tempo de espera:** o Timeout evita que o fluxo chamador aguarde indefinidamente por uma dependência externa.
- **Separação de responsabilidades:** os mecanismos ficam encapsulados no adaptador resiliente, sem exigir alterações nos casos de uso.

### Negativas e Limitações

- **Complexidade adicional:** a camada de resiliência introduz indireção entre a aplicação e o gateway concreto.
- **Custo de novas tentativas:** cada repetição pode aumentar a latência total da operação.
- **Limitação do Timeout:** o encerramento da espera do chamador não encerra à força a thread que já está executando a operação externa. A chamada pode continuar em segundo plano até terminar.
- **Configuração de parâmetros:** limiares, tempos de espera e número de tentativas precisam ser ajustados conforme o comportamento dos serviços externos.

## Implementação

A implementação foi entregue no [Pull Request #4](https://github.com/Pamorimd/nexus-order-system/pull/4), que integrou os mecanismos de resiliência aos gateways de pagamento.
