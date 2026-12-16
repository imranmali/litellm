/**
 * PrettyMessagesView - Datadog-style view with Input/Output cards
 * Two main cards showing request and response with token counts and costs.
 * Detects realtime API responses and renders a specialized view.
 */

import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { Button } from "@/components/ui/button";
import { copyToClipboard } from "@/utils/dataUtils";
import { parseMessages, parseResponsesWebSocketTurns } from "./prettyMessagesUtils";
import { InputCard } from "./InputCard";
import { OutputCard } from "./OutputCard";
import { SectionHeader } from "./SectionHeader";
import { SimpleMessageBlock } from "./SimpleMessageBlock";
import { isRealtimeResponse, RealtimePrettyView } from "./RealtimePrettyView";

interface PrettyMessagesViewProps {
  request: unknown;
  response: unknown;
  responsesWebSocket?: boolean;
  recordedMessages?: unknown;
  metrics?: {
    prompt_tokens?: number;
    completion_tokens?: number;
    input_cost?: number;
    output_cost?: number;
  };
}

const TURNS_PER_PAGE = 25;

function ResponsesWebSocketOutput({
  turns,
  metrics,
}: {
  turns: ReturnType<typeof parseResponsesWebSocketTurns>;
  metrics: PrettyMessagesViewProps["metrics"];
}) {
  const { t } = useTranslation();
  const [selectedPage, setSelectedPage] = useState(0);
  const lastPage = Math.ceil(turns.length / TURNS_PER_PAGE) - 1;
  const page = Math.min(selectedPage, lastPage);
  const start = page * TURNS_PER_PAGE;
  const visible = turns.slice(start, start + TURNS_PER_PAGE);
  const copyPage = () => {
    const text = visible.map(({ message, error }) => [message?.content, error].filter(Boolean).join("\n")).join("\n\n");
    if (text.trim()) void copyToClipboard(text, t("logs.detail.outputCard.copied"));
  };

  return (
    <div className="overflow-hidden rounded-md border border-border">
      <SectionHeader
        type="output"
        tokens={metrics?.completion_tokens}
        cost={metrics?.output_cost}
        turnCount={turns.length}
        onCopy={copyPage}
      />
      <ol className="divide-y divide-border" start={start + 1}>
        {visible.map(({ status, message, error }, index) => (
          <li key={start + index} className="space-y-2 px-4 py-3">
            <h4 className="text-sm font-medium">
              {t("logs.detail.responsesWebSocket.turn", {
                number: start + index + 1,
                status: t(`logs.detail.responsesWebSocket.${status}`),
              })}
            </h4>
            {message && (
              <SimpleMessageBlock label="ASSISTANT" content={message.content} toolCalls={message.toolCalls} />
            )}
            {error && <p className="break-words text-sm text-destructive">{error}</p>}
          </li>
        ))}
      </ol>
      {lastPage > 0 && (
        <div className="flex items-center justify-between border-t border-border p-3">
          <Button variant="outline" size="sm" disabled={page === 0} onClick={() => setSelectedPage(page - 1)}>
            {t("logs.detail.responsesWebSocket.previous")}
          </Button>
          <Button variant="outline" size="sm" disabled={page === lastPage} onClick={() => setSelectedPage(page + 1)}>
            {t("logs.detail.responsesWebSocket.next")}
          </Button>
        </div>
      )}
    </div>
  );
}

export function PrettyMessagesView({
  request,
  response,
  metrics,
  responsesWebSocket,
  recordedMessages,
}: PrettyMessagesViewProps) {
  const turns = useMemo(
    () => (responsesWebSocket ? parseResponsesWebSocketTurns(response) : []),
    [response, responsesWebSocket],
  );
  if (isRealtimeResponse(response)) {
    return <RealtimePrettyView response={response} metrics={metrics} />;
  }

  const { requestMessages, responseMessage } = parseMessages(request, response);
  const input =
    responsesWebSocket && !requestMessages.length
      ? parseMessages(recordedMessages, undefined).requestMessages
      : requestMessages;

  return (
    <div>
      {/* Input Card */}
      <InputCard messages={input} promptTokens={metrics?.prompt_tokens} inputCost={metrics?.input_cost} />

      {/* Output Card */}
      {turns.length ? (
        <ResponsesWebSocketOutput turns={turns} metrics={metrics} />
      ) : (
        <OutputCard
          message={responseMessage}
          completionTokens={metrics?.completion_tokens}
          outputCost={metrics?.output_cost}
        />
      )}
    </div>
  );
}
