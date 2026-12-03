# Company Due Diligence Summarisation

## 1. What a good summary is for this team, and why

The team reviews company records before selecting potential suppliers or project partners. Each record contains company information, directors, shareholders, financial statements and litigation history.

A good summary should reduce the amount of information the team needs to process while retaining important findings that may influence whether a company is worth a closer look.

In my understanding, a good summary should be:

- **Accurate:** Statements and figures should be supported by the company record.
- **Concise:** Avoid unnecessarily reproducing information from the full record.
- **Relevant:** Prioritise information that may be useful during initial company screening.
- **Contextual:** Describe financial changes and recurring conditions across available years.
- **Objective:** Avoid unsupported assumptions and conclusions.

The summary should describe what the available data shows rather than decide whether a company is suitable as a supplier or project partner.

## 2. What you built

### Data Understanding

I started by exploring the dataset to understand its structure, available information and differences between company records.

The exploration included:

- Missing values, duplicate company identifiers and empty records.
- Company status and industry distributions.
- Financial year coverage, financial ratios and audit opinions.
- Revenue changes and profitability.
- Directors, shareholders and recent appointments.
- Litigation types, statuses and claim amounts.

I also explored companies with different characteristics, including companies with missing financial information, financial losses, non-unqualified audit opinions and litigation.

This helped identify information that could be useful when generating company summaries.

### Development Approach

The solution uses an LLM through the Groq API to generate summaries based on the available company records.

The development followed an iterative process:

```mermaid
flowchart LR
    A[Understand Data] --> B[Prepare Prompt and Context]
    B --> C[Generate Summary]
    C --> D[Review Output]
    D --> E[Identify Issues]
    E --> B
```

### Prompt Iterations

#### Initial Attempt

The first attempt generated summaries in table format. Although the information was organised, the output mainly reproduced the original data rather than summarising it.

This was not particularly useful because the reader still needed to interpret a large amount of information.

#### Baseline

The baseline generated a more descriptive summary. However, the output was lengthy and included information that was not necessary for initial screening.

The model also introduced interpretations and potential explanations that were not explicitly supported by the record. For example, it attributed improvements in gross profit margin to better cost control or pricing power.

#### V1 and V2

The subsequent iterations focused on refining the prompt to produce a shorter and more focused summary.

Although V2 was more concise than the baseline, there were still issues with how financial information was interpreted and how financial patterns were described.

This led to a change in approach rather than relying solely on further prompt refinement.

#### V3

In V3, I introduced a Python function to extract and calculate derived facts from the company record.

These include:

- Percentage changes in revenue and profit after tax.
- Available financial years and gaps between reporting years.
- Years with negative profit after tax or free cash flow.
- Years with debt-service coverage below 1.0.
- Audit opinions.
- Director appointments and shareholding information.
- Litigation counts and claim amounts.

The derived facts are provided to the LLM alongside the original company record.

The purpose is to reduce the need for the LLM to perform arithmetic, count records or identify recurring financial conditions independently.

The prompt also defines financial terminology, information priorities and restrictions on unsupported statements. A target length of 120–220 words is specified to encourage concise summaries.

### Design Decisions

Some of the derived facts are based on predefined conditions.

A debt-service coverage ratio below 1.0 is highlighted because it indicates that the amount available for debt servicing, as represented by the ratio, is insufficient to cover debt-service obligations.

Negative profit after tax and negative free cash flow are identified across available financial years to distinguish between recurring conditions and those occurring in specific years.

Other conditions, such as director appointments within 90 days and company name changes within 12 months, are preliminary reporting rules. These thresholds have not been validated against the team's actual screening requirements.

These conditions are used to identify information for summarisation rather than assign a risk score to a company.

### Implementation

```mermaid
flowchart TD
    A[Company Record] --> B[Python Preprocessing]
    A --> D[LLM Context]
    B --> C[Derived Facts]
    C --> D
    E[System Prompt] --> F[LLM]
    D --> F
    F --> G[Generated Summary]
```

The implementation consists of two main Python files:

- `function.py`: Extracts and calculates derived facts from each company record.
- `summarizer.py`: Combines the company record, derived facts and system prompt, sends them to the LLM and saves the generated summary.

The implementation also handles temporary API failures through retries and saves raw model responses separately from the processed summaries.

## 3. How you know whether it's good

The evaluation during development was exploratory and qualitative rather than based on a formal scoring framework.

I reviewed the generated outputs across different iterations to identify problems with summary content, length and interpretation of information.

For example, the summaries generated for Unity Global Trading Sdn. Bhd. (SYN-000029) show the following differences:

| Aspect | Baseline | V2 | V3 |
|---|---|---|---|
| Structure | Detailed analysis with multiple sections | Shorter paragraphs | Shorter paragraphs with defined information priorities |
| Free cash flow | Confused operating cash flow with free cash flow | Described free cash flow as turning negative in FY2024 | Described negative free cash flow across all available years |
| Operating profit margin | Reported approximately 0.05% | Reported approximately 4.5% for FY2023 and FY2024 | Reported a decline from 5.09% to 4.55% |
| Financial interpretation | Included potential explanations for changes in profitability | Reduced unnecessary explanations | Focused on describing reported changes |
| Director appointments | Focused on potential conflicts of interest | Mentioned recent appointments | Included appointment dates and shareholding percentages |

These differences helped identify areas where the prompt and input context could be improved.

However, comparing generated summaries alone is insufficient to establish factual accuracy. Each statement would need to be checked against the original company record.

While V3 addresses several issues observed in earlier outputs, I have not established a systematic evaluation process or measured its factual accuracy across the entire dataset.

Therefore, the current results demonstrate the refinement of the approach rather than a validated measure of overall summary quality.

## 4. What you'd do next, and how you'd keep improving it

### Current Problem

The current evaluation relies on qualitative review of generated summaries. Although several issues were identified and addressed through successive iterations, there is no consistent way to measure whether a new version performs better across different company records.

Providing derived facts reduces the need for the LLM to perform calculations but does not guarantee that the generated summary is factually accurate or complete.

### What Is Worth Exploring

I would explore a more systematic evaluation approach by selecting companies with different characteristics and identifying important facts from their original records.

The generated summaries could then be evaluated based on factual accuracy, coverage of important information and unsupported statements.

This would provide a more consistent basis for comparing future iterations and determining whether changes to the prompt or preprocessing logic result in meaningful improvements.


## Using AI Tools

The following AI tools were used during the development of this solution:

- **ChatGPT:** Assisted with exploratory data analysis, brainstorming the summarisation approach, refining prompts, reviewing generated summaries and refining the case study documentation.
- **Claude:** Used to generate `function.py`, which extracts and calculates derived facts from the company records before passing them to the LLM.
- **LLM via Groq API:** Used to generate company summaries and experiment with different prompt iterations.