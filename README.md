# Train Booking Assistant (IRCTC-Style)

An AI-powered Train Ticket Booking Assistant built with **FastAPI** (Backend) and **Next.js** (Frontend). It features a professional **IRCTC-inspired** UI and uses **LangChain** with **Gemini** for agentic tool execution.

## 🚀 Features

- **AI-Agentic Booking**: Search, check availability, and book tickets through a conversational interface.
- **IRCTC Design**: Professional UI mimicking the official Indian Railways platform.
- **Multi-Step Flow**: Interactive booking with a "Pending Payment" pause for user approval.
- **Observability**: Integrated with **Netra** for real-time monitoring and metrics.
- **Persistence**: Thread-based session management for long-running conversations.

---

## 🛠️ Tech Stack

- **Frontend**: Next.js, Tailwind CSS, Lucide Icons, Framer Motion.
- **Backend**: FastAPI, LangChain, LangGraph, Google Gemini Pro.
- **Database**: Mock JSON (for development and simulation).
- **Monitoring**: Netra SDK.

---

## 📂 Project Structure

```bash
booking_agent/
├── backend/            # FastAPI Application
│   ├── app/
│   │   ├── agent/      # AI Logic & Tools
│   │   ├── services/   # Business Logic (Booking, Payment)
│   │   ├── core/       # Configuration & Metrics
│   │   └── schema/     # Pydantic Data Models
│   └── main.py         # Entry point
├── frontend/           # Next.js Application
│   ├── src/
│   │   └── app/        # Chat UI & Components
│   └── tailwind.config.ts
└── .gitignore          # Root Ignore File
```

---

## 🚦 Getting Started

### 1. Prerequisites
- Python 3.10+
- Node.js 18+
- [Google Gemini API Key](https://aistudio.google.com/app/apikey)
- [Netra API Key](https://netra.arize.com)

### 2. Backend Setup
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Setup Environment
cp .env.example .env
# Edit .env with your keys

# Run Server
python -m app.main
```

### 3. Frontend Setup
```bash
cd frontend
npm install

# Setup Environment
cp .env.example .env

# Run Dev Server
npm run dev
```

---

## 🚉 Usage

1. Open `http://localhost:3000`.
2. Start a conversation: *"I'm user_001. Are there any trains from New Delhi to Varanasi on April 15th?"*
3. Select a train and follow the interactive flow to complete your booking.

---

## 🧪 Testing

- **Payment Simulation**: Use the amount `13.37` in the service to simulate a payment failure.
- **Trace Ingestion**: Spans and metrics are automatically exported to **Netra** using the configured user IDs.

---

## 📄 License
MIT
