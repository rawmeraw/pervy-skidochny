"use client";

import { useState } from "react";

export function CopyButton({ code, promoId }: { code: string; promoId: number }) {
  const [done, setDone] = useState(false);
  async function onCopy() {
    try {
      await navigator.clipboard.writeText(code);
    } catch {
      const t = document.createElement("textarea");
      t.value = code;
      document.body.appendChild(t);
      t.select();
      document.execCommand("copy");
      t.remove();
    }
    fetch(`/api/copy/${promoId}/`, { method: "POST" }).catch(() => {});
    setDone(true);
    setTimeout(() => setDone(false), 1600);
  }
  return (
    <button type="button" className="copy-btn" onClick={onCopy}>
      {done ? "Скопировано ✓" : "Копировать"}
    </button>
  );
}
