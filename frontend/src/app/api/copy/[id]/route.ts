import { NextResponse } from "next/server";

const API = process.env.API_URL || "http://127.0.0.1:8766";

export async function POST(_req: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  try {
    const res = await fetch(`${API}/api/v1/promos/${id}/copy/`, { method: "POST" });
    return NextResponse.json({ ok: res.ok }, { status: res.ok ? 200 : 502 });
  } catch {
    return NextResponse.json({ ok: false }, { status: 502 });
  }
}
