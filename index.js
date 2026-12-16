const express = require('express');
const app = express();
app.use(express.json());

// Rota de saúde (opcional, mas útil para testar se está no ar)
app.get('/', (req, res) => res.send('OK'));

// Rota /callback (GET e POST para cobrir OAuth ou Webhooks)
app.all('/callback', (req, res) => {
  console.log('Callback recebido:', req.method, req.query, req.body);
  res.status(200).json({ status: 'received' });
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, '0.0.0.0', () => {
  console.log(`Servidor rodando na porta ${PORT}`);
});
