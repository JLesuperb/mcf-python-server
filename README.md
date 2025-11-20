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

## 📁 Structure
