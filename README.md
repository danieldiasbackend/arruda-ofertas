# Arruda Ofertas

Aplicação em Python para transformar um link de anúncio do Mercado Livre em uma mensagem de oferta pronta para copiar e publicar no WhatsApp. A aplicação também está sendo preparada para integrar com a API do Mercado Livre e, no futuro, buscar ofertas e cupons e gerar links de afiliado automaticamente.

## Status atual

- **Funciona:** recebe um link de anúncio com código MLB, consulta os dados públicos do item, gera uma frase de efeito e monta a mensagem.
- **Em desenvolvimento:** busca automática de ofertas e cupons, geração de links de afiliado e fluxo de autorização OAuth com o Mercado Livre.
- **Aguardando:** aprovação da aplicação no DevCenter do Mercado Livre, necessária para os recursos que dependem de autenticação.

## Executar localmente

Requer Python 3.9 ou superior e não precisa de dependências externas.

```powershell
python server.py
```

Abra [http://127.0.0.1:8000](http://127.0.0.1:8000), cole um link de anúncio com código MLB e selecione **Gerar oferta**. A mensagem pode ser editada antes de usar **Copiar mensagem**.

## Frase de efeito

Sem configuração adicional, a frase é criada localmente, com variações por categoria do produto, sem custo e sem chave de API.

Opcionalmente, configure a variável `OPENAI_API_KEY` no ambiente antes de iniciar o servidor para gerar frases com a API da OpenAI. A chave é usada somente pelo servidor e não deve ser colocada no HTML nem compartilhada. Chamadas à API podem gerar cobrança. Para trocar o modelo, defina também `OPENAI_MODEL`. O padrão é `gpt-6-luna`.

## Links aceitos

- Anúncios individuais do Mercado Livre com código MLB.
- Links curtos `meli.la`, resolvidos automaticamente.
- Vitrines de afiliado (`/social/`), quando a página tem um produto em destaque.

Se a API de itens bloquear a consulta, a aplicação usa os dados disponíveis no cartão de destaque da vitrine. Vitrines sem produto em destaque e anúncios que não estejam acessíveis pela API não podem ser processados.

**Importante:** hoje o texto de compra usa o link informado, sem conversão para link de afiliado. A geração do link de afiliado ainda não está implementada.

## Deploy (Render)

O serviço roda com o comando `python server.py`. O host e a porta são lidos das variáveis de ambiente `HOST` e `PORT`, e a chave da OpenAI deve ser definida como variável secreta no painel.

A rota `/callback` existe para receber o código de autorização do Mercado Livre. Por enquanto ela só valida a presença do código. A troca por token será implementada depois da aprovação da aplicação.

## Testes

```powershell
python -m unittest
```

Os testes não acessam a rede: as chamadas ao Mercado Livre e à OpenAI são simuladas.

## Segurança

- Não versionar `.env`, chaves ou o Client Secret do Mercado Livre.
- O `.gitignore` deve incluir `.venv/`, `__pycache__/` e `.env`.
