<<<<<<< HEAD
# Formatador de ofertas para WhatsApp

Aplicação local em Python para transformar um link de anúncio do Mercado Livre em uma mensagem de oferta editável e pronta para copiar no WhatsApp. Ela cria uma frase de efeito relacionada ao produto sem exigir uma chave de API.

## Executar

Requer Python 3.9 ou superior e não precisa de dependências externas.

```powershell
python server.py
```

Abra [http://127.0.0.1:8000](http://127.0.0.1:8000), cole um link de anúncio com código MLB e selecione **Gerar oferta**. A mensagem pode ser editada antes de usar **Copiar mensagem**.

O servidor consulta a API pública de itens do Mercado Livre. Sem configuração adicional, a frase é criada localmente com variações por categoria do produto, sem custo de IA e sem chave. Ela é inserida logo abaixo do título.

Opcionalmente, configure `OPENAI_API_KEY` no ambiente antes de iniciar o servidor para gerar frases com a API da OpenAI. A chave é usada somente pelo servidor Python; não a coloque no HTML nem compartilhe publicamente. Chamadas à API podem gerar cobrança. Para escolher outro modelo, defina também `OPENAI_MODEL`; o padrão é `gpt-6-luna`.

Links curtos do Mercado Livre são resolvidos automaticamente. Se o link abrir uma vitrine de afiliado, a aplicação usa o produto marcado como destaque na página para buscar título e preço; se a API de itens bloquear a consulta, usa os dados disponíveis no próprio cartão da vitrine. O texto de compra mantém o link original, preservando o fluxo de afiliado. Vitrines sem produto em destaque e anúncios individuais que não estejam acessíveis pela API não podem ser processados.

## Testes

```powershell
python -m unittest
```
=======
# arruda-ofertas
Aplicação para buscar ofertas do Mercado Livre e gerar mensagens de divulgação como afiliado.
>>>>>>> f18c2fe70201bd6cfc05f0437c904f0fe08c21a7
