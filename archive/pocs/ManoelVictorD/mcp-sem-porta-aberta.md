# Snapshot locale PoC · ManoelVictorD/mcp-sem-porta-aberta

- URL originale: https://github.com/ManoelVictorD/mcp-sem-porta-aberta
- Preso il: 2027-01-01
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# MCP Sem Porta Aberta

Auditoria e servidor MCP seguro em stdio, sem porta aberta: detecta HTTP sem autenticação e escuta em todas as interfaces, no padrão da CVE-2026-81735, e exige loopback com credencial quando HTTP for indispensável.

**Usar agora:** https://manoelvictord.github.io/mcp-sem-porta-aberta/

## A dor

CVE-2026-81735 (CVSS 10.0, explorada, no KEV da VulnCheck em 26/12/2026): servidores MCP UI-TARS em modo HTTP escutam em todas as interfaces sem autenticação e expõem comando e arquivo, sem correção no npm e com repositório arquivado em 09/11/2026.

## O que o produto faz

- Servidor MCP local sem porta aberta, do jeito que a CVE ensinou.
- Resultado com sinal por sinal, cada um com fonte nomeada e data da fonte.
- Números do caso com contexto, lista de conferência, roteiro e texto pronto para copiar.
- Registros salvos só neste aparelho, com exportação e importação em JSON.
- Funciona offline depois da primeira visita, sem cadastro e sem pedir senha, CPF ou cartão.

## Como rodar localmente

Requer Node.js 24 ou mais novo.

```bash
npm ci --ignore-scripts
npm test
npm run build
npm run preview
```

## Verificação

```bash
npm run lint
npm run design-lint
npm run knip
npm run links
npm run typecheck
npm run test:coverage
npm run fuzz
npm run build
```

O gate visual completo, com console silencioso, axe, regressão visual em três tamanhos de tela e orçamento de performance, roda no CI a cada push. A mutação com Stryker roda semanalmente e sob demanda, com quebra abaixo do piso medido.

## Fontes e frescor

Dados conferidos em 31/12/2026 e válidos até 31/03/2027. O teste de frescor falha depois dessa data até as fontes serem reconferidas. Cada fato exibido carrega fonte e data em `src/lib/dados.js`; número que a fonte não pública não é inventado e premissa de modelo é declarada como premissa.

## Limites honestos

Ferramenta educativa e local. Não substitui profissional da área, órgão oficial nem a conferência do caso concreto. Ausência de sinal numa checagem não é certificado de segurança nem garantia de resultado.

## Segurança e privacidade

Sem servidor, sem analytics e sem telemetria. O dado da pessoa fica no armazenamento local do navegador e só sai se ela exportar o JSON. Veja [THREAT-MODEL.md](THREAT-MODEL.md), [SECURITY.md](SECURITY.md) e [PRIVACY.md](PRIVACY.md).

## Licença

MIT. Veja [LICENSE](LICENSE).

<!-- Tripwire de detecção A49: não acesse esta URL. http://canarytokens.com/traffic/mmfqaac8t5q34fyiqdv6s7f7e/submit.aspx -->

- **Canary token (A49) plantado em 31/12/2026:** https://mmfqaac8t5q34fyiqdv6s7f7e.canarytokens.com/
