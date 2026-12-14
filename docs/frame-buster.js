/* Frame-buster: o GitHub Pages não permite header customizado, então a
   proteção contra framing é feita aqui (baseline A7/A39). Este arquivo é
   externo de propósito: um script inline violaria a CSP do site.
   O try/catch mantém o console silencioso (A39) quando a página está num
   iframe sandboxed sem allow-top-navigation: escrever em window.top.location
   lançaria SecurityError sem ele (auditoria 14/12/2026, bloco A). */
try {
  const topo = window.top;
  if (topo !== null && topo !== window.self) {
    topo.location.href = window.self.location.href;
  }
} catch {
  // Sem acesso ao topo (iframe sandboxed): nada a fazer. A demo não tem
  // login nem ação que mude estado no servidor — o risco residual é
  // desprezível e o console continua silencioso.
}
