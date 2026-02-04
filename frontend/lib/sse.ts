export function openAskStream(
    url: string,
    body: any,
    onUpdate: (data: any) => void,
    onError?: (e: any) => void
) {
    const es = new EventSource(
        `${url}?payload=${encodeURIComponent(JSON.stringify(body))}`
    );
    es.addEventListener("update", (ev: MessageEvent) =>
        onUpdate(JSON.parse(ev.data))
    );
    es.onerror = (e) => {
        onError?.(e);
        es.close();
    };
    return () => es.close();
}
