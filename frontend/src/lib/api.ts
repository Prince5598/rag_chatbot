const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function ingestVideos(
  videoAUrl: string,
  videoBUrl: string
) {
  const res = await fetch(`${API_BASE}/api/ingest`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ video_a_url: videoAUrl, video_b_url: videoBUrl }),
  });
  if (!res.ok) throw new Error("Ingest failed");
  return res.json();
}

export async function getIngestStatus(sessionId: string) {
  const res = await fetch(`${API_BASE}/api/ingest/${sessionId}/status`);
  if (!res.ok) throw new Error("Status check failed");
  return res.json();
}

export async function streamChat(
  sessionId: string,
  message: string,
  onToken: (token: string) => void,
  onCitation: (citation: any) => void,
  onDone: () => void
) {
  const response = await fetch(`${API_BASE}/api/chat/${sessionId}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message }),
  });

  if (!response.ok) throw new Error("Chat failed");
  if (!response.body) throw new Error("No response body");

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    const chunk = decoder.decode(value);
    const lines = chunk.split("\n").filter((l) => l.startsWith("data: "));

    for (const line of lines) {
      const data = line.replace("data: ", "");
      if (data === "[DONE]") {
        onDone();
        return;
      }

      try {
        const parsed = JSON.parse(data);
        if (parsed.type === "token") {
          onToken(parsed.content || "");
        } else if (parsed.type === "citation") {
          onCitation(parsed.citation);
        }
      } catch {
        // Skip malformed lines
      }
    }
  }
}

export async function checkHealth() {
  const res = await fetch(`${API_BASE}/api/health`);
  return res.json();
}