# Healthcare PA Intelligence System

## Project Vision
AI-powered prior authorization requirements research system for healthcare RCM. Demonstrates agentic AI orchestration to solve real healthcare administrative problems without requiring customer data.

## Strategic Context
- **Demo project** for a Prospective Collaboration
- **Problem**: Prior auth requirements change constantly, causing denials
- **Market size**: $15B+ annual impact from PA-related denials
- **Approach**: Multi-agent system using public payer data

## Technical Architecture

### Core Agents
1. **Web Scraping Agent** - Monitors payer websites for policy updates
2. **Document Processor Agent** - Processes HTML/PDF policy documents  
3. **Extraction Agent** - Converts unstructured text to structured PA requirements
4. **Orchestrator** - Coordinates agent workflow and handles errors

### Tech Stack
- **Backend**: FastAPI (async)
- **AI**: Anthropic Claude API
- **Data**: Redis (caching), Pydantic (models)
- **Web**: httpx + BeautifulSoup
- **Deployment**: Docker ready

### Current Focus
- **Phase 1**: Anthem + CPT 99213 (office visit) proof of concept
- **Phase 2**: Add 3-4 major payers, 10 common CPT codes
- **Demo target**: Live research of PA requirements for any CPT/payer combo

## Key Design Decisions
- **Public data only** - No PHI or customer data required
- **Extensible architecture** - Easy to add new payers/procedures
- **Production patterns** - Rate limiting, caching, proper error handling
- **Async throughout** - Handle long-running research tasks

## RCM Domain Knowledge Applied
- Understanding of 837P transaction formats
- Knowledge of common denial codes (CO-16, CO-197, etc.)
- Familiarity with payer-specific workflows
- Prior auth pain points from billing operations

## Current Status
- [ ] Project structure generated
- [ ] Core agents implemented
- [ ] Anthem integration working
- [ ] Basic API endpoints functional
- [ ] Demo interface created

## Next Steps
1. Generate initial project structure
2. Implement web scraping for Anthem policy pages
3. Create document processing pipeline
4. Build structured data extraction
5. Add simple web interface for demo

## Demo Value Proposition
Shows combination of:
- **Healthcare domain expertise** (RCM knowledge)
- **AI/ML system architecture** (agentic orchestration)
- **Startup execution** (working code, not just slides)
- **Problem-solution fit** (addresses real $15B pain point)

## Notes for Claude Code
- Prioritize working functionality over perfect code
- Focus on demonstrable results for healthcare audience
- Ensure all components work together end-to-end
- Include proper logging and error handling for demo reliability
- Always use virtual environment for running the code.
- use python3 for running code
- Always follow red-green refactor TDD approach while developing code.