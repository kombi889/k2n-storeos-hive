# K2N StoreOS - Hive

> **Local AI First. Cloud Optional.**
>
> **LLM/VLM-based Multi-Agent Operating System for Physical Spaces**
>
> Powered by **Ollama** · Driven by **Hive**

---

# Overview

**K2N StoreOS** is an AI-native platform that enables autonomous physical spaces through **LLM**, **VLM**, and **Multi-Agent** technologies.

Unlike traditional unmanned stores that rely on isolated systems, StoreOS allows the entire space to become an intelligent AI agent capable of understanding people, communicating naturally, and controlling physical devices.

The first implementation is an **Autonomous Café**, but the platform is designed to support any AI-powered physical environment.

Examples include:

* ☕ Autonomous Café
* 📚 Study Café
* 🏪 Convenience Store
* 🛍 Retail Store
* 🏢 Smart Office
* 🌱 Smart Farm

---

# Vision

We believe people should communicate with **spaces**, not machines.

Instead of operating multiple systems—

* Kiosk
* POS
* Coffee Machine
* PLC
* Camera
* Mobile App
* Lighting
* Door Lock

Users simply talk to a single AI.

The AI understands intent, reasons about the environment, plans actions, and controls physical devices autonomously.

---

# Local AI First

StoreOS is designed around a **Local AI First** philosophy.

Rather than depending entirely on cloud services, inference runs locally through **Ollama**, enabling a private, low-latency, and cost-efficient AI platform.

Benefits include:

* ✅ Offline operation
* ✅ Low latency
* ✅ Privacy by design
* ✅ Lower operating costs
* ✅ Edge AI deployment
* ✅ Flexible model replacement

Cloud-based APIs such as OpenAI can be integrated when needed, but **Ollama is the primary inference engine**.

---

# Hive Architecture

Hive is the Multi-Agent framework behind StoreOS.

```text
                    Hive

              Main Orchestrator
                     │
      ┌──────────────┼──────────────┐
      │              │              │
 Customer       Manager        Planner
   Agent          Agent          Agent
      │              │
      └──────────────┘
             Shared Memory
                    │
      ┌─────────────┼─────────────┐
      │             │             │
 Vision      Device Agent    Analytics
  Agent            │            Agent
                   │
            Raspberry Pi
                   │
      PLC / Camera / Sensors / IoT
```

---

# AI Stack

## Inference Engine

* Ollama ⭐
* OpenAI API (Optional)

---

## Large Language Models

* Qwen 3
* Llama 3
* Gemma
* DeepSeek
* Mistral
* Any Ollama-compatible LLM

---

## Vision Language Models

* Qwen2.5-VL
* InternVL
* Llama Vision
* Any Ollama-compatible VLM

---

## Agent Framework

* Hive Multi-Agent Framework
* Tool Calling
* Function Calling
* Planning
* Memory
* MCP (Planned)

---

## Knowledge

* RAG (Planned)
* Vector Database (Planned)
* Long-term Memory (Planned)

---

# Core Features

## Customer Agent

* Conversational ordering
* Voice interaction
* Personalized recommendations
* Mobile AI assistant
* Kiosk AI

---

## Manager Agent

* Store monitoring
* Inventory management
* Event logging
* Device monitoring
* AI assistant

---

## Device Agent

Controls physical devices through Raspberry Pi and PLC.

Supported devices include:

* Coffee Machine
* Door Lock
* Lighting
* Display
* Speaker
* Camera
* Sensors

---

## Vision Agent

Uses VLMs for visual understanding.

Examples:

* Occupancy detection
* Product recognition
* Cleanliness inspection
* Customer behavior understanding
* Safety monitoring

---

# Technology Stack

## AI

* Ollama
* OpenAI
* Python
* LangGraph (Planned)
* MCP (Planned)

## Backend

* FastAPI
* WebSocket
* REST API

## Frontend

* React
* Flutter (Planned)

## Hardware

* Raspberry Pi
* PLC
* GPIO
* Camera
* Speaker
* Microphone
* Sensors

---

# MVP Scope

The first MVP implements an Autonomous Café.

### Customer

* Voice ordering
* Chat ordering
* AI recommendations

### Store

* Device control
* AI monitoring
* Dashboard
* Event logging

### AI

* Local LLM
* Local VLM
* Multi-Agent
* Tool Calling

---

# Roadmap

```text
Autonomous Café
        │
        ▼
Study Café
        │
        ▼
Convenience Store
        │
        ▼
Retail
        │
        ▼
Smart Office
        │
        ▼
AI Physical Space Platform
```

---

# Project Structure

```text
storeos/

├── backend/
│   ├── agents/
│   ├── api/
│   ├── memory/
│   ├── planner/
│   └── services/
│
├── frontend/
│   ├── kiosk/
│   ├── mobile/
│   └── dashboard/
│
├── device/
│   ├── raspberry_pi/
│   ├── plc/
│   ├── camera/
│   └── sensors/
│
├── models/
├── docs/
├── scripts/
└── docker/
```

---

# Mission

> **Building spaces that understand people.**

K2N StoreOS is an AI-native operating system that combines **LLMs**, **VLMs**, **Ollama**, and **Multi-Agent orchestration** to create intelligent physical spaces.

Our goal is not simply to automate stores.

Our goal is to build the operating system for the next generation of AI-powered physical environments.

---

## Status

🚧 **MVP Under Development**

Current target:

**Autonomous Café**

---

**Powered by Hive**
