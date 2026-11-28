export function Topo({ passo }: { passo?: string }) {
  if (!passo) return null;
  return (
    <div className="topo">
      <span className="passo">{passo}</span>
    </div>
  );
}
