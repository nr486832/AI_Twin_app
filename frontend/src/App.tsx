import { useEffect, useMemo, useState } from "react";
import "./App.css";

const API_URL =
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api/v1";

type MessageRole = "user" | "assistant";

interface ApiConversation {
  conversation_id: string;
  contact_name: string;
  contact_id: string | null;
  created_at: string;
}

interface ApiMessage {
  message_id: string;
  conversation_id: string;
  role: MessageRole;
  content: string;
  created_at: string;
}

interface ChatMessage {
  id: string;
  text: string;
  sender: "me" | "contact";
  time: string;
}

interface Chat {
  id: string;
  name: string;
  avatar: string;
  online: boolean;
  unread: number;
  messages: ChatMessage[];
}

interface AIReplyResponse {
  conversation_id: string;
  provider: string;
  model: string;
  suggestions: {
    id: string;
    text: string;
    tone: string;
  }[];
}

interface SentimentResponse {
  conversation_id: string;
  sentiment: "positive" | "negative" | "neutral" | "mixed";
  confidence: number;
  emotions: string[];
  explanation: string;
  textual_cues: string[];
  provider: string;
}

interface SentimentState {
  messageId: string;
  loading: boolean;
  result?: SentimentResponse;
  error?: string;
}

type Tone =
  | "Friendly"
  | "Playful"
  | "Romantic"
  | "Confident"
  | "Professional";

interface Suggestion {
  label: string;
  tone: string;
  text: string;
}

function formatTime(value: string): string {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "";

  return date.toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  });
}

function mapMessage(message: ApiMessage): ChatMessage {
  return {
    id: message.message_id,
    text: message.content,
    sender: message.role === "user" ? "me" : "contact",
    time: formatTime(message.created_at),
  };
}

function getAvatar(name: string): string {
  if (name.toLowerCase().includes("sarah")) return "👩";
  if (name.toLowerCase().includes("john")) return "👨";
  if (name.toLowerCase().includes("emma")) return "👩🏻";
  return "🙂";
}

// Local fallback suggestions, used when the FastAPI AI endpoint is unavailable.
function createSuggestions(
  incomingMessage: string,
  tone: Tone
): Suggestion[] {
  const message = incomingMessage.toLowerCase();

  const replies: Record<Tone, string[]> = {
    Friendly: [
      "That sounds nice! Tell me more 😊",
      "Haha, I would love to hear more about it!",
      "Sounds good! What are you thinking?",
    ],
    Playful: [
      "Oh really? Now you have my attention 😄",
      "Haha, you always come up with something interesting!",
      "I wasn't expecting that! What's the next surprise? 😉",
    ],
    Romantic: [
      "That sounds lovely. It would be even better together ❤️",
      "You just made me smile 😊",
      "I was hoping we'd get to spend some time together.",
    ],
    Confident: [
      "Sounds interesting. Let's make it happen.",
      "I'm open to that. Let's plan something good.",
      "I like the idea. Let's see where it goes.",
    ],
    Professional: [
      "That sounds good. Please share a few more details.",
      "Thanks for letting me know. I'll take a look.",
      "Understood. Let's discuss the next steps.",
    ],
  };

  const selected = [...replies[tone]];

  if (
    message.includes("?") ||
    message.startsWith("what") ||
    message.startsWith("how")
  ) {
    selected[0] =
      tone === "Professional"
        ? "Thanks for asking. Let me explain."
        : "That's a good question! What do you think? 😊";
  }

  if (message.includes("thank")) {
    selected[0] = "You're always welcome! 😊";
  }

  if (
    message.includes("weekend") ||
    message.includes("plan") ||
    message.includes("meet")
  ) {
    selected[1] =
      tone === "Professional"
        ? "Let's coordinate a suitable time."
        : "We should definitely make a plan! 😉";
  }

  return selected.map((text, index) => ({
    label: `Suggestion ${index + 1}`,
    tone,
    text,
  }));
}

function App() {
  const [chats, setChats] = useState<Chat[]>([]);
  const [message, setMessage] = useState("");
  const [activeChat, setActiveChat] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  const [selectedTone, setSelectedTone] = useState<Tone>("Friendly");
  const [suggestions, setSuggestions] = useState<Suggestion[]>([]);
  const [generating, setGenerating] = useState(false);
  const [aiError, setAiError] = useState("");
  const [sentimentResults, setSentimentResults] = useState<
    Record<string, SentimentState>
  >({});

  const currentChat = chats.find((chat) => chat.id === activeChat);

  const filteredChats = useMemo(
    () =>
      chats.filter((chat) =>
        chat.name.toLowerCase().includes(search.toLowerCase())
      ),
    [chats, search]
  );

  // Load conversations when the application starts.
  useEffect(() => {
    void loadConversations();
  }, []);

  async function loadConversations() {
    try {
      setLoading(true);
      setError("");

      const response = await fetch(`${API_URL}/conversations/`);

      if (!response.ok) {
        throw new Error("Unable to load conversations.");
      }

      let conversations: ApiConversation[] = await response.json();

      // Create a default conversation if none exists.
      if (conversations.length === 0) {
        const createResponse = await fetch(`${API_URL}/conversations/`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            contact_name: "Sarah Wilson",
            contact_id: "sarah001",
          }),
        });

        if (!createResponse.ok) {
          throw new Error("Unable to create the default conversation.");
        }

        const newConversation: ApiConversation =
          await createResponse.json();

        conversations = [newConversation];
      }

      const loadedChats = await Promise.all(
        conversations.map(async (conversation): Promise<Chat> => {
          const messagesResponse = await fetch(
            `${API_URL}/conversations/${conversation.conversation_id}/messages`
          );

          if (!messagesResponse.ok) {
            throw new Error(
              `Unable to load messages for ${conversation.contact_name}.`
            );
          }

          const apiMessages: ApiMessage[] = await messagesResponse.json();

          return {
            id: conversation.conversation_id,
            name: conversation.contact_name,
            avatar: getAvatar(conversation.contact_name),
            online: true,
            unread: 0,
            messages: apiMessages.map(mapMessage),
          };
        })
      );

      setChats(loadedChats);

      if (loadedChats.length > 0) {
        setActiveChat(loadedChats[0].id);
      }
    } catch (err) {
      console.error("Conversation loading error:", err);
      setError(
        err instanceof Error
          ? err.message
          : "Cannot connect to the backend. Check whether FastAPI is running."
      );
    } finally {
      setLoading(false);
    }
  }

  function selectChat(chatId: string) {
    setActiveChat(chatId);
    setSuggestions([]);
    setAiError("");
    setError("");
  }

  // Send a message to FastAPI.
  async function sendMessage(text?: string) {
    const messageText = (text ?? message).trim();

    if (!messageText || !activeChat || sending) return;

    try {
      setSending(true);
      setError("");

      const response = await fetch(
        `${API_URL}/conversations/${activeChat}/messages`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            content: messageText,
            role: "user",
          }),
        }
      );

      if (!response.ok) {
        throw new Error("Message sending failed.");
      }

      const savedMessage: ApiMessage = await response.json();

      setChats((previousChats) =>
        previousChats.map((chat) =>
          chat.id === activeChat
            ? {
                ...chat,
                messages: [...chat.messages, mapMessage(savedMessage)],
              }
            : chat
        )
      );

      setMessage("");
      setSuggestions([]);
    } catch (err) {
      console.error("Message sending error:", err);
      setError(
        err instanceof Error
          ? err.message
          : "Unable to send message. Please try again."
      );
    } finally {
      setSending(false);
    }
  }

  // Generate three AI reply suggestions (FastAPI first, local fallback).
  async function generateAIReplies() {
    if (!currentChat || generating) return;

    const latestIncoming = [...currentChat.messages]
      .reverse()
      .find((item) => item.sender === "contact");

    if (!latestIncoming) {
      setAiError("A message from your contact is needed to generate replies.");
      setSuggestions([]);
      return;
    }

    try {
      setGenerating(true);
      setAiError("");
      setSuggestions([]);

      const history = currentChat.messages
        .filter((item) => item.id !== latestIncoming.id)
        .slice(-20)
        .map((item) => ({
          role: item.sender === "contact" ? "user" : "assistant",
          content: item.text,
        }));

      const response = await fetch(`${API_URL}/ai/replies`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          conversation_id: currentChat.id,
          contact_name: currentChat.name,
          latest_message: latestIncoming.text,
          tone: selectedTone.toLowerCase(),
          history,
        }),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => null);
        throw new Error(
          errorData?.detail || "Unable to generate AI replies."
        );
      }

      const data: AIReplyResponse = await response.json();

      setSuggestions(
        data.suggestions.map((item, index) => ({
          label: `Suggestion ${index + 1}`,
          tone: selectedTone,
          text: item.text,
        }))
      );
    } catch (err) {
      console.error("AI reply generation error:", err);

      // Fall back to local demo suggestions so the UI still works.
      setSuggestions(createSuggestions(latestIncoming.text, selectedTone));
      setAiError(
        err instanceof Error
          ? `${err.message} Showing demo suggestions instead.`
          : "Something went wrong. Showing demo suggestions instead."
      );
    } finally {
      setGenerating(false);
    }
  }

  async function analyzeMessageSentiment(msg: ChatMessage) {
    if (!currentChat) return;

    setSentimentResults((previous) => ({
      ...previous,
      [msg.id]: {
        messageId: msg.id,
        loading: true,
      },
    }));

    try {
      const history = currentChat.messages
        .filter((item) => item.id !== msg.id)
        .slice(-20)
        .map((item) => ({
          role: item.sender === "contact" ? "user" : "assistant",
          content: item.text,
        }));

      const response = await fetch(`${API_URL}/sentiment/analyze`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          conversation_id: currentChat.id,
          message: msg.text,
          context: history,
        }),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => null);
        throw new Error(errorData?.detail || "Sentiment analysis failed.");
      }

      const result: SentimentResponse = await response.json();

      setSentimentResults((previous) => ({
        ...previous,
        [msg.id]: {
          messageId: msg.id,
          loading: false,
          result,
        },
      }));
    } catch (err) {
      setSentimentResults((previous) => ({
        ...previous,
        [msg.id]: {
          messageId: msg.id,
          loading: false,
          error:
            err instanceof Error
              ? err.message
              : "Unable to analyze sentiment.",
        },
      }));
    }
  }

  function changeTone(tone: Tone) {
    setSelectedTone(tone);
    setSuggestions([]);
    setAiError("");
  }

  async function copySuggestion(text: string) {
    try {
      await navigator.clipboard.writeText(text);
    } catch (err) {
      console.error("Copy failed:", err);
      setAiError("Unable to copy. Please check browser clipboard permissions.");
    }
  }

  // Renamed from "useSuggestion": a "use" prefix is treated as a React Hook
  // by the ESLint rules-of-hooks rule and triggers an error.
  function applySuggestion(text: string) {
    setMessage(text);
  }

  if (loading) {
    return (
      <div className="messenger" style={{ display: "grid", placeItems: "center" }}>
        <p>Loading your conversations...</p>
      </div>
    );
  }

  return (
    <div className="messenger">
      {/* LEFT SIDEBAR */}
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-logo">◉</div>
          <h2>ChatApp</h2>
        </div>

        <div className="search-box">
          <span>⌕</span>
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search conversations..."
          />
        </div>

        <div className="chat-list">
          {filteredChats.map((chat) => {
            const lastMessage = chat.messages[chat.messages.length - 1];

            return (
              <div
                key={chat.id}
                className={`chat-item ${
                  activeChat === chat.id ? "selected" : ""
                }`}
                onClick={() => selectChat(chat.id)}
              >
                <div className="avatar">
                  {chat.avatar}
                  {chat.online && <span className="online-dot" />}
                </div>

                <div className="chat-info">
                  <div className="chat-name">
                    <strong>{chat.name}</strong>
                    <span>{lastMessage?.time ?? ""}</span>
                  </div>

                  <div className="chat-preview">
                    <span>
                      {lastMessage?.text ?? "Start a conversation"}
                    </span>
                    {chat.unread > 0 && <small>{chat.unread}</small>}
                  </div>
                </div>
              </div>
            );
          })}

          {filteredChats.length === 0 && (
            <p style={{ padding: 15, color: "#9ca9bc", fontSize: 12 }}>
              No conversations found.
            </p>
          )}
        </div>

        <div className="profile">
          <div className="profile-avatar">N</div>
          <div>
            <strong>You</strong>
            <span>Online</span>
          </div>
          <span className="profile-menu">⋮</span>
        </div>
      </aside>

      {/* MAIN CHAT AREA */}
      <main className="chat-area">
        {currentChat ? (
          <>
            <header className="chat-header">
              <div className="contact-info">
                <div className="header-avatar">
                  {currentChat.avatar}
                  {currentChat.online && <span className="online-dot" />}
                </div>

                <div>
                  <h3>{currentChat.name}</h3>
                  <span>
                    {currentChat.online ? "Online" : "Last seen recently"}
                  </span>
                </div>
              </div>

              <div className="header-actions">
                <button type="button" title="Voice call">☎</button>
                <button type="button" title="Video call">▣</button>
                <button type="button" title="More options">⋮</button>
              </div>
            </header>

            <section className="messages">
              {currentChat.messages.map((msg) => {
                const sentiment = sentimentResults[msg.id];

                return (
                <div
                  key={msg.id}
                  className={`message-row ${
                    msg.sender === "me" ? "sent" : "received"
                  }`}
                >
                  {msg.sender === "contact" && (
                    <div className="message-small-avatar">
                      {currentChat.avatar}
                    </div>
                  )}

                  <div
                    className={`bubble ${
                      msg.sender === "me" ? "sent" : "received"
                    }`}
                  >
                    <p>{msg.text}</p>
                    <span>{msg.time}</span>
                  </div>

                  {msg.sender === "contact" && (
                    <div className="sentiment-actions">
                      <button
                        type="button"
                        className="sentiment-analyze-button"
                        onClick={() => void analyzeMessageSentiment(msg)}
                        disabled={sentiment?.loading}
                      >
                        {sentiment?.loading
                          ? "Analyzing..."
                          : "🧠 Analyze sentiment"}
                      </button>

                      {sentiment?.error && (
                        <div className="sentiment-error">
                          {sentiment.error}
                        </div>
                      )}

                      {sentiment?.result && (
                        <div className="sentiment-result">
                          <strong>
                            Sentiment: {sentiment.result.sentiment}
                          </strong>

                          <p>
                            Confidence:{" "}
                            {(sentiment.result.confidence * 100).toFixed(0)}%
                          </p>

                          <p>
                            Emotions: {sentiment.result.emotions.join(", ")}
                          </p>

                          <p>{sentiment.result.explanation}</p>

                          <small>
                            Textual cues:{" "}
                            {sentiment.result.textual_cues.join(", ")}
                          </small>
                        </div>
                      )}
                    </div>
                  )}
                </div>
                );
              })}

              {currentChat.messages.length === 0 && (
                <p
                  style={{
                    textAlign: "center",
                    color: "#9ca9bc",
                    margin: "auto",
                    fontSize: 13,
                  }}
                >
                  Start a conversation with {currentChat.name}.
                </p>
              )}
            </section>

            {/* AI ASSISTANT */}
            <section className="ai-assistant">
              <div className="ai-assistant-header">
                <div className="ai-title">
                  <div className="ai-icon">✦</div>
                  <div>
                    <h3>Personal AI Twin</h3>
                    <span>Smart reply assistant</span>
                  </div>
                </div>

                <button
                  className="ai-regenerate"
                  type="button"
                  onClick={() => void generateAIReplies()}
                  disabled={generating}
                >
                  ↻ {generating ? "Generating..." : "Generate replies"}
                </button>
              </div>

              <div className="ai-controls">
                {(
                  [
                    "Friendly",
                    "Playful",
                    "Romantic",
                    "Confident",
                    "Professional",
                  ] as Tone[]
                ).map((tone) => (
                  <button
                    key={tone}
                    type="button"
                    className={selectedTone === tone ? "active" : ""}
                    onClick={() => changeTone(tone)}
                  >
                    {tone}
                  </button>
                ))}
              </div>

              {generating && (
                <div className="ai-loading">
                  ✨ Preparing your suggestions...
                </div>
              )}

              {aiError && <div className="ai-error">{aiError}</div>}

              {!generating && suggestions.length > 0 && (
                <div className="ai-suggestions">
                  {suggestions.map((suggestion, index) => (
                    <article
                      className="ai-suggestion-card"
                      key={`${suggestion.tone}-${index}`}
                    >
                      <div className="ai-card-label">
                        <strong>{suggestion.label}</strong>
                        <span>{suggestion.tone}</span>
                      </div>

                      <p>{suggestion.text}</p>

                      <div className="ai-card-actions">
                        <button
                          type="button"
                          onClick={() => void copySuggestion(suggestion.text)}
                        >
                          Copy
                        </button>

                        <button
                          type="button"
                          className="primary"
                          onClick={() => applySuggestion(suggestion.text)}
                        >
                          Use reply
                        </button>
                      </div>
                    </article>
                  ))}
                </div>
              )}

              {!generating && suggestions.length === 0 && !aiError && (
                <div
                  style={{
                    color: "#9ca9bc",
                    fontSize: 12,
                  }}
                >
                  Select a tone and click Generate replies to get three
                  suggestions based on the latest incoming message.
                </div>
              )}
            </section>

            {/* MESSAGE INPUT */}
            <form
              className="message-footer"
              onSubmit={(event) => {
                event.preventDefault();
                void sendMessage();
              }}
            >
              <button
                className="attach-button"
                type="button"
                title="Attachment"
              >
                +
              </button>

              <div className="message-input">
                <input
                  value={message}
                  onChange={(event) => setMessage(event.target.value)}
                  placeholder="Type a message..."
                />
              </div>

              <button
                className="send-button"
                type="submit"
                disabled={sending || !message.trim()}
                title="Send message"
              >
                {sending ? "…" : "➤"}
              </button>
            </form>

            {error && (
              <div
                style={{
                  padding: "8px 18px",
                  color: "#ff8b8b",
                  background: "#071225",
                  fontSize: 12,
                }}
              >
                {error}
              </div>
            )}
          </>
        ) : (
          <div
            style={{
              display: "grid",
              placeItems: "center",
              height: "100%",
              color: "#9ca9bc",
            }}
          >
            Select a conversation to start chatting.
          </div>
        )}
      </main>
    </div>
  );
}

export default App;