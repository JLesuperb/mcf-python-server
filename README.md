# MCF Python Server

A lightweight FastAPI service for communicating with the MCF (Module de Contrôle de Facturation) device using the official *Protocole MCF–SFE v1.0*.

## 🚀 Features
- FastAPI REST API
- Full MCF protocol frame support (SOH, LEN, SEQ, CMD, DATA, AMB, BCC, ETX)
- Implemented commands:
  - **C1h** – MCF machine status
  - **C2h** – Server/DGI connection status
- Clean serial communication via pyserial
- Modern FastAPI lifespan initialization

## 🏗️ Architecture Overview

┌───────────────────────┐
│       REST Client     │  ← (Browser, Postman, POS System)
└───────────┬───────────┘
            │ HTTP/JSON
            ▼
┌───────────────────────┐
│      FastAPI Server   │
│  (main.py + lifespan) │
└───────────┬───────────┘
            │ SDK Calls
            ▼
┌───────────────────────┐
│       MCF SDK         │
│    (mcf_sdk.py)       │
└───────────┬───────────┘
            │ RS-232C (115200 8N1)
            ▼
┌───────────────────────┐
│  MCF Fiscal Hardware  │
└───────────────────────┘

## 📁 Structure
MCFPythonServer/
│
├── main.py # FastAPI server + REST endpoints
├── mcf_sdk.py # Low-level SDK for MCF protocol
├── requirements.txt
└── README.md # Full documentation

## ⚙️ Installation
### 1. Clone the repository
git clone https://github.com/yourrepo/MCFPythonServer.git
cd MCFPythonServer
### 2. Install dependencies
pip install -r requirements.txt

## ▶️ Running the Server
uvicorn main:app --host 0.0.0.0 --port 8089

## 🌐 API Endpoints
### 1. API Health Check
GET /
### 2. MCF Status — C1h
GET /mc/status/mcf
### 3. Server Connection Status — C2h
GET /mc/status/server

