export default function BrandPanel() {
  return (
    <div className="relative hidden w-[42%] max-w-lg flex-col justify-between overflow-hidden border-r border-line bg-surface px-10 py-12 lg:flex">
      <div
        className="pointer-events-none absolute inset-0 opacity-[0.07]"
        style={{
          backgroundImage:
            'radial-gradient(circle at 1px 1px, #49D6AC 1px, transparent 0)',
          backgroundSize: '28px 28px',
        }}
      />
      <p className="relative font-display text-2xl font-semibold text-paper">Cipher</p>

      <div className="relative space-y-6">
        <p className="font-display text-3xl font-semibold leading-tight text-paper">
          Every message,
          <br />
          sealed and signed.
        </p>
        <ul className="space-y-3 text-sm text-muted">
          <li className="flex items-center gap-2">
            <Dot /> RSA-2048 + AES-256-GCM envelope encryption
          </li>
          <li className="flex items-center gap-2">
            <Dot /> RSA-PSS signatures verified on every message
          </li>
          <li className="flex items-center gap-2">
            <Dot /> Per-conversation key fingerprints you can verify
          </li>
        </ul>
      </div>

      <p className="relative text-xs text-muted">Cipher Chat — reference client</p>
    </div>
  )
}

function Dot() {
  return <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-signal" />
}
