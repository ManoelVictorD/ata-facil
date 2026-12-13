/* Frame-buster: o GitHub Pages não permite header customizado, então a
   proteção contra framing é feita aqui (baseline A7/A39). Este arquivo é
   externo de propósito: um script inline violaria a CSP do site. */
if (window.top !== window.self) {
  window.top.location = window.self.location;
}
