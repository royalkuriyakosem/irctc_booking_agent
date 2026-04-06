"use client";

import { useState, useRef, useEffect } from "react";
import { Send, User, Bot, Loader2, Calendar, Plane, Hotel, Car } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { cn } from "@/lib/utils";

interface Message {
  id: string;
  role: "user" | "bot";
  content: string;
  timestamp: Date;
}

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: "1",
      role: "bot",
      content: "Hello! I'm your Booking Assistant. I can help you with flights, hotels, and rentals. How can I assist you today?",
      timestamp: new Date(),
    },
  ]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [threadId, setThreadId] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, isLoading]);

  const handleSend = async () => {
    if (!input.trim() || isLoading) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      role: "user",
      content: input,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    const currentInput = input;
    setInput("");
    setIsLoading(true);

    try {
      const response = await fetch("http://127.0.0.1:8000/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          prompt: currentInput,
          thread_id: threadId,
        }),
      });

      if (!response.ok) throw new Error("Failed to fetch response");

      const data = await response.json();
      
      const botMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: "bot",
        content: data.response,
        timestamp: new Date(),
      };

      setMessages((prev) => [...prev, botMessage]);
      if (data.thread_id) setThreadId(data.thread_id);
    } catch (error) {
      console.error(error);
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: "bot",
        content: "Sorry, I'm having trouble connecting to the server. Please check if the backend is running at http://localhost:8000.",
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex h-screen w-full flex-col bg-background text-foreground font-sans selection:bg-irctc-blue/10">
      {/* IRCTC Header */}
      <header className="fixed top-0 left-0 right-0 z-50 flex h-16 items-center justify-between bg-irctc-blue px-6 shadow-md shadow-black/20">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-white shadow-sm transition-transform hover:scale-105 active:scale-95">
            <Calendar className="h-6 w-6 text-irctc-blue" />
          </div>
          <div className="flex flex-col leading-none">
            <h1 className="text-xl font-bold tracking-tight text-white uppercase">
              IRCTC <span className="text-irctc-orange">Assistant</span>
            </h1>
            <span className="text-[10px] text-white/70 font-medium tracking-widest uppercase">Next Generation e-Ticketing</span>
          </div>
        </div>
        <div className="flex items-center gap-4">
          <div className="hidden md:flex items-center gap-6 text-sm font-bold text-white/90">
            <div className="flex items-center gap-2 hover:text-irctc-orange transition-colors cursor-pointer uppercase tracking-tighter">
               <Plane className="h-4 w-4" /> Flights
            </div>
            <div className="flex items-center gap-2 hover:text-irctc-orange transition-colors cursor-pointer uppercase tracking-tighter">
               <Hotel className="h-4 w-4" /> Hotels
            </div>
          </div>
          <div className="h-6 w-[1px] bg-white/20 hidden md:block"></div>
          <button className="flex items-center gap-2 rounded-md bg-irctc-orange px-4 py-1.5 text-xs font-bold text-white shadow-lg shadow-black/10 transition-all hover:brightness-110 active:scale-95">
            LOG IN
          </button>
        </div>
      </header>

      {/* Main Chat Area */}
      <main className="relative flex flex-1 flex-col overflow-hidden pt-16">
        <div 
          ref={scrollRef}
          className="flex-1 overflow-y-auto px-4 py-8 scroll-smooth"
        >
          <div className="mx-auto flex max-w-3xl flex-col gap-8">
            <AnimatePresence initial={false}>
              {messages.map((message) => (
                <motion.div
                  key={message.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.3 }}
                  className={cn(
                    "flex w-full group",
                    message.role === "user" ? "justify-end" : "justify-start"
                  )}
                >
                  <div className={cn(
                    "flex max-w-[85%] gap-4",
                    message.role === "user" ? "flex-row-reverse" : "flex-row"
                  )}>
                    <div className={cn(
                      "flex h-9 w-9 shrink-0 items-center justify-center rounded-lg shadow-sm border",
                      message.role === "user" 
                        ? "bg-irctc-orange border-irctc-orange text-white" 
                        : "bg-white border-slate-200 text-irctc-blue"
                    )}>
                      {message.role === "user" ? <User className="h-5 w-5" /> : <Bot className="h-5 w-5" />}
                    </div>
                    
                    <div className="flex flex-col gap-1.5">
                      <div className={cn(
                        "rounded-xl px-5 py-4 shadow-sm border transition-all",
                        message.role === "user" 
                          ? "bg-irctc-blue text-white rounded-tr-none border-irctc-blue" 
                          : "bg-white text-slate-800 border-slate-200 border-l-4 border-l-irctc-blue rounded-tl-none hover:shadow-md"
                      )}>
                        {message.role === "bot" && (
                          <div className="mb-2 flex items-center justify-between border-b pb-1 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                             <span>Official Response</span>
                             <span>{message.timestamp.toLocaleDateString()}</span>
                          </div>
                        )}
                        <div className="text-[15px] leading-relaxed whitespace-pre-wrap">
                          {message.content}
                        </div>
                      </div>
                      <span className={cn(
                        "text-[10px] font-bold text-slate-400 px-1",
                        message.role === "user" ? "text-right" : "text-left"
                      )}>
                        {message.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                      </span>
                    </div>
                  </div>
                </motion.div>
              ))}
            </AnimatePresence>
            
            {isLoading && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="flex items-start gap-4"
              >
                <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-white border border-slate-200 text-irctc-blue shadow-sm">
                  <Loader2 className="h-5 w-5 animate-spin" />
                </div>
                <div className="mt-1.5 flex items-center gap-2 px-3 py-1 text-slate-400">
                  <span className="text-[10px] font-bold uppercase tracking-widest animate-pulse">Requesting Availability...</span>
                </div>
              </motion.div>
            )}
          </div>
        </div>

        {/* Input Area */}
        <div className="bg-white border-t border-slate-200 p-6 flex flex-col gap-4 shadow-2xl">
          <div className="mx-auto w-full max-w-3xl">
            <div className="flex flex-wrap justify-center gap-2 mb-4">
              {["New Delhi to Varanasi", "Check CC Class", "PNR Status"].map((suggestion) => (
                <button
                  key={suggestion}
                  onClick={() => setInput(suggestion)}
                  className="text-[10px] px-4 py-1.5 rounded-md bg-slate-100 border border-slate-200 text-slate-600 hover:bg-irctc-blue-light hover:text-irctc-blue transition-all uppercase font-bold tracking-tighter"
                >
                  {suggestion}
                </button>
              ))}
            </div>

            <div className="relative flex items-center bg-slate-50 border border-slate-300 rounded-xl p-2 focus-within:border-irctc-blue focus-within:ring-2 focus-within:ring-irctc-blue/10 transition-all">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    handleSend();
                  }
                }}
                placeholder="Ask me about trains, PNR or bookings..."
                className="flex-1 bg-transparent border-none focus:ring-0 text-slate-800 placeholder:text-slate-400 px-4 py-3 text-base outline-none font-medium"
              />
              
              <button
                onClick={handleSend}
                disabled={isLoading || !input.trim()}
                className="flex h-12 px-6 items-center justify-center gap-2 rounded-lg bg-irctc-orange text-white font-bold uppercase tracking-widest text-sm shadow-md transition-all hover:brightness-110 active:scale-95 disabled:grayscale"
              >
                Search <Send className="h-4 w-4" />
              </button>
            </div>
            
            <p className="mt-3 text-center text-[10px] text-slate-400 font-medium uppercase tracking-tight">
              Indian Railway Catering and Tourism Corporation Ltd. © 2026
            </p>
          </div>
        </div>
      </main>
    </div>
  );
}
