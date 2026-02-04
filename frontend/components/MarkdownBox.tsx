import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

type Props = { value: string };

export default function MarkdownBox({ value }: Props) {
    return (
        <div style={{ lineHeight: 1.6, fontSize: 13 }}>
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {value || ""}
            </ReactMarkdown>
        </div>
    );
}
