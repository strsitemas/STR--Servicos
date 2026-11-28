// Apenas destinos internos conhecidos; parâmetros externos não controlam redirecionamentos.
export function destinoSeguro(search: string) {
  const next = new URLSearchParams(search).get("next");
  return next === "/str" || next === "/contratar" || next === "/wizard/profissionais" ? next : "/wizard/conta";
}
export const INTENCAO_SERVICO = "str-servico-escolhido";
export const UUID_PERFIL = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
