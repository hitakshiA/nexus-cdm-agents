# NEXUS CDM - Agent Architecture

**Neural EXpert Unified System for Clinical Data Management**

Multi-agent AI system demonstrating GPT-5.2 tool calling with real clinical trial data execution.

## Overview

This application showcases a multi-agent architecture for clinical data management:

- **Orchestrator Agent** - Routes tasks and coordinates between specialized agents
- **Data Steward Agent** - Handles data quality queries and reconciliation
- **Medical Monitor Agent** - Processes safety signals and adverse events
- **Regulatory Compliance Agent** - Validates GCP/ICH compliance

## Architecture

```mermaid
flowchart TB
    subgraph Input
        U[User Query]
    end

    subgraph Orchestrator
        O[Orchestrator Agent]
        O --> |Route| D
        O --> |Route| M
        O --> |Route| R
    end

    subgraph Specialists
        D[Data Steward Agent]
        M[Medical Monitor Agent]
        R[Regulatory Agent]
    end

    subgraph Tools
        D --> T1[Data Tools]
        M --> T2[Safety Tools]
        R --> T3[Compliance Tools]
    end

    subgraph Data
        T1 --> DB[(Clinical Data)]
        T2 --> DB
        T3 --> DB
    end

    U --> O

    style O fill:#569cd6,color:#fff
    style D fill:#4ec9b0,color:#fff
    style M fill:#ce9178,color:#fff
    style R fill:#c586c0,color:#fff
```

## Agent Collaboration Flow

```mermaid
sequenceDiagram
    participant User
    participant Orchestrator
    participant DataSteward
    participant MedicalMonitor
    participant Tools

    User->>Orchestrator: Submit query
    Orchestrator->>Orchestrator: Analyze intent
    Orchestrator->>DataSteward: Route data task
    DataSteward->>Tools: Execute data tools
    Tools-->>DataSteward: Return results
    DataSteward->>MedicalMonitor: Flag safety issue
    MedicalMonitor->>Tools: Execute safety tools
    Tools-->>MedicalMonitor: Return analysis
    MedicalMonitor-->>Orchestrator: Compile response
    Orchestrator-->>User: Final response
```

## Features

- Real-time GPT-5.2 Responses API integration
- 15 specialized tools across data, safety, and compliance domains
- Live tool execution with reasoning traces
- Agent collaboration visualization
- Proactive insights panel

## Tech Stack

- **Model**: GPT-5.2 with Responses API
- **Framework**: Streamlit
- **Data**: Real Excel clinical trial data (7 studies, 1,457 patients, 409 sites)

## Setup

### Prerequisites
- Python 3.9+
- OpenAI API key with GPT-5.2 access

### Local Installation

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

### Streamlit Cloud

1. Fork this repository
2. Connect to Streamlit Cloud
3. Add secret in app settings:
   ```toml
   OPENAI_API_KEY = "your-api-key"
   ```

## Project Structure

```
agent-architecture/
├── streamlit_app.py      # Main Streamlit application
├── config.py             # Configuration and API settings
├── data_quality_index.py # DQI calculation module
├── requirements.txt      # Python dependencies
├── agents/               # Agent implementations
│   └── tools/           # Tool definitions
├── core/                # Core utilities
└── data/                # Clinical trial datasets
```

## Related Apps

- [Analytics Engine](https://github.com/akash-mondal/analytics-engine) - DQI/KRI calculations
- [Data Platform](https://github.com/akash-mondal/data-platform) - Data ingestion pipeline

---

*Built for NEST 2.0 Hackathon | Problem Statement 1*
