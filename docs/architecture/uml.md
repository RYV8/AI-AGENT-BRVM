# Schema UML global

## 1. Architecture systeme

```mermaid
flowchart LR
    User[User browser] --> Public[Public Next.js pages]
    User --> App[Protected /app pages]

    Public --> Next[Next.js App Router]
    App --> Next
    Next --> FastAPI[FastAPI backend]

    FastAPI --> Auth[Auth / Billing / WhatsApp / Academy]
    FastAPI --> Ingest[Ingestion]
    FastAPI --> Knowledge[Knowledge / RAG]
    FastAPI --> Analytics[Analytics]
    FastAPI --> Orchestrator[Analysis orchestrator]
    FastAPI --> Realtime[Realtime engine]

    Ingest --> Raw[(storage/raw)]
    Analytics --> Ana[(storage/analytics)]
    Knowledge --> DB[(PostgreSQL / Supabase)]
    Analytics --> DB
    Orchestrator --> DB
    Realtime --> DB
    Auth --> DB
    FastAPI --> LLM[LLM providers]
```

## 2. UML des entites coeur

```mermaid
classDiagram
    class SourceRegistry
    class ListedCompany
    class CompanyAlias
    class SourceDocument
    class DocumentChunk
    class DocumentEmbedding
    class MarketPriceDaily
    class FinancialPeriod
    class FinancialStatementLine
    class Dividend
    class CorporateAction
    class DailyFactor
    class CompanySnapshot
    class RiskFlag
    class ValuationBand
    class AnalysisRun
    class AnalysisReport
    class AnalysisCitation
    class CitationRecord
    class NewsArticle
    class SentimentSnapshot
    class PriceIntraday
    class RealtimeEvent
    class AlertDispatch
    class TrainingTrack
    class TrainingCourse
    class TrainingLesson
    class TrainingResource

    ListedCompany "1" --> "many" CompanyAlias : aliases
    SourceRegistry "1" --> "many" SourceDocument : sources
    SourceRegistry "1" --> "many" MarketPriceDaily : market data
    SourceRegistry "1" --> "many" FinancialPeriod : fundamentals
    SourceRegistry "1" --> "many" FinancialStatementLine : fundamentals
    SourceRegistry "1" --> "many" Dividend : fundamentals
    SourceRegistry "1" --> "many" PriceIntraday : intraday
    SourceRegistry "1" --> "many" RealtimeEvent : realtime

    ListedCompany "1" --> "many" MarketPriceDaily : prices
    ListedCompany "1" --> "many" FinancialPeriod : periods
    ListedCompany "1" --> "many" FinancialStatementLine : lines
    ListedCompany "1" --> "many" Dividend : dividends
    ListedCompany "1" --> "many" CorporateAction : actions
    ListedCompany "1" --> "many" DailyFactor : factors
    ListedCompany "1" --> "1" CompanySnapshot : snapshot
    ListedCompany "1" --> "many" RiskFlag : risks
    ListedCompany "1" --> "many" ValuationBand : valuation
    ListedCompany "1" --> "many" NewsArticle : news
    ListedCompany "1" --> "many" SentimentSnapshot : sentiment
    ListedCompany "1" --> "many" DocumentChunk : rag chunks
    ListedCompany "1" --> "many" PriceIntraday : intraday
    ListedCompany "1" --> "many" RealtimeEvent : realtime
    ListedCompany "1" --> "many" AnalysisRun : analysis

    SourceDocument "1" --> "many" DocumentChunk : split
    SourceDocument "1" --> "many" FinancialPeriod : evidence
    SourceDocument "1" --> "many" FinancialStatementLine : evidence
    SourceDocument "1" --> "many" Dividend : evidence
    SourceDocument "1" --> "many" CorporateAction : evidence
    SourceDocument "1" --> "many" CitationRecord : citations
    SourceDocument "1" --> "many" AnalysisCitation : citations

    DocumentChunk "1" --> "many" DocumentEmbedding : model versions
    DocumentChunk "1" --> "many" CitationRecord : proof
    DocumentChunk "1" --> "many" AnalysisCitation : proof

    AnalysisRun "1" --> "1" AnalysisReport : report
    AnalysisRun "1" --> "many" AnalysisCitation : evidence

    RealtimeEvent "1" --> "many" AlertDispatch : dispatch

    TrainingTrack "1" --> "many" TrainingCourse : contains
    TrainingCourse "1" --> "many" TrainingLesson : contains
    TrainingLesson "1" --> "many" TrainingResource : contains
```

## Lecture du schema

- Les tables `listed_companies`, `source_registry` et `source_documents` servent de socle.
- Les tables de fondamental sont branchées sur `listed_companies` et souvent sur `source_documents`.
- Le RAG repose sur `document_chunks` -> `document_embeddings` -> `citation_records`.
- L'agent final est stocke dans `analysis_runs` -> `analysis_reports` -> `analysis_citations`.
- Le temps reel s'appuie sur `price_intraday`, `realtime_events` et `alert_dispatches`.
