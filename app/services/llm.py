import re
from typing import Dict, Any, Optional, Tuple, List
from enum import Enum

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from loguru import logger


class LLMProvider(str, Enum):
    """Supported LLM providers."""

    OPENAI = 'openai'
    ANTHROPIC = 'anthropic'


class OpenAIModel(str, Enum):
    """Available OpenAI models."""

    GPT_4O = 'gpt-4o'
    GPT_4O_MINI = 'gpt-4o-mini'
    GPT_4_TURBO = 'gpt-4-turbo'
    GPT_35_TURBO = 'gpt-3.5-turbo'


class AnthropicModel(str, Enum):
    """Available Anthropic models."""

    CLAUDE_3_5_SONNET = 'claude-3-5-sonnet-20241022'
    CLAUDE_3_HAIKU = 'claude-3-haiku-20240307'
    CLAUDE_3_OPUS = 'claude-3-opus-20240229'


class LLMService:
    """Unified LLM service using LangChain."""

    def __init__(self, provider: str, model: str, api_key: str):
        self.provider = provider
        self.model = model
        self.api_key = api_key
        self.llm = self._create_llm(provider, model, api_key)
        self.chain = self._create_chain()

    def _create_llm(self, provider: str, model: str, api_key: str):
        """Create LangChain LLM instance."""
        if provider == LLMProvider.OPENAI:
            return ChatOpenAI(model=model, api_key=api_key, temperature=0.3, max_tokens=1000)
        elif provider == LLMProvider.ANTHROPIC:
            return ChatAnthropic(model=model, api_key=api_key, temperature=0.3, max_tokens=1000)
        else:
            raise ValueError(f'Unsupported LLM provider: {provider}')

    def _create_chain(self):
        """Create LangChain processing chain."""
        system_message = """You are a bioinformatics expert analyzing gene-disease correlations.
Provide a detailed analysis and assign a correlation score from 0.0 to 1.0.
End your response with "CORRELATION_SCORE: X.X" where X.X is the numeric score."""

        prompt = ChatPromptTemplate.from_messages([('system', system_message), ('human', '{analysis_prompt}')])

        return prompt | self.llm | StrOutputParser()

    async def analyze_gene_disease_correlation(
        self,
        gene_data: Dict[str, Any],
        disease_data: Dict[str, Any],
        associations_data: Optional[Dict[str, Any]] = None,
    ) -> Tuple[Optional[str], Optional[float]]:
        """Analyze gene-disease correlation using LangChain."""

        # Demo mode for testing - check if API key is a test key
        if self.api_key.startswith('test-') or self.api_key == 'demo':
            return self._get_demo_analysis(gene_data, disease_data, associations_data)

        analysis_prompt = self._build_analysis_prompt(gene_data, disease_data, associations_data)

        try:
            analysis_text = await self.chain.ainvoke({'analysis_prompt': analysis_prompt})

            correlation_score = self._extract_correlation_score(analysis_text)

            return analysis_text, correlation_score

        except Exception as e:
            error_msg = str(e)
            if 'insufficient_quota' in error_msg or '429' in error_msg:
                logger.error(f'LLM API quota exceeded ({self.provider}/{self.model}): {e}')
            elif 'invalid_api_key' in error_msg or '401' in error_msg:
                logger.error(f'LLM API key invalid ({self.provider}/{self.model}): {e}')
            else:
                logger.error(f'LLM API error ({self.provider}/{self.model}): {e}')
            return None, None

    def _build_analysis_prompt(
        self,
        gene_data: Dict[str, Any],
        disease_data: Dict[str, Any],
        associations_data: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Build analysis prompt from the data."""
        prompt = f"""
Analyze the potential correlation between the following gene and disease:

GENE INFORMATION:
- Name: {gene_data.get('name', 'Unknown')}
- ID: {gene_data.get('id', 'Unknown')}
- Description: {gene_data.get('description', 'No description available')}

DISEASE INFORMATION:
- Name: {disease_data.get('name', 'Unknown')}
- ID: {disease_data.get('id', 'Unknown')}
- Description: {disease_data.get('description', 'No description available')}
"""

        if associations_data and associations_data.get('associatedTargets'):
            associated_targets = associations_data.get('associatedTargets', {})

            if associated_targets.get('rows') and len(associated_targets['rows']) > 0:
                prompt += '\nASSOCIATION DATA FROM OPENTARGETS:\n'
                for row in associated_targets['rows'][:3]:  # Limit to first 3
                    target = row.get('target', {})
                    disease = row.get('disease', {})
                    score = row.get('score', 0)
                    datasource_scores = row.get('datasourceScores', [])

                    prompt += f'- Target: {target.get("approvedSymbol", "Unknown")} × Disease: {disease.get("name", "Unknown")} (Overall Score: {score:.3f})\n'

                    # Add datasource-specific scores if available
                    if datasource_scores:
                        for ds_score in datasource_scores[:2]:  # Show top 2 datasource scores
                            ds_id = ds_score.get('id', 'Unknown')
                            ds_score_val = ds_score.get('score', 0)
                            prompt += f'  • {ds_id}: {ds_score_val:.3f}\n'
            else:
                prompt += '\nNOTE: No association data available from OpenTargets. Please provide analysis based on general biological knowledge.\n'
        else:
            prompt += (
                '\nNOTE: OpenTargets data unavailable. Please provide analysis based on general biological knowledge.\n'
            )

        prompt += """
Please provide:
1. A detailed analysis of the potential biological relationship
2. Evidence supporting or refuting the correlation
3. Clinical relevance if any
4. A correlation score from 0.0 (no correlation) to 1.0 (strong correlation)

End with: CORRELATION_SCORE: X.X
"""
        return prompt

    def _get_demo_analysis(
        self,
        gene_data: Dict[str, Any],
        disease_data: Dict[str, Any],
        associations_data: Optional[Dict[str, Any]] = None,
    ) -> Tuple[str, float]:
        """Generate demo analysis for testing purposes."""
        gene_symbol = gene_data.get('approvedSymbol', 'Unknown Gene')
        disease_name = disease_data.get('name', 'Unknown Disease')

        # Generate realistic demo analysis based on the gene-disease pair
        analysis = f"""## Gene-Disease Correlation Analysis

**Gene:** {gene_symbol} ({gene_data.get('approvedName', 'Unknown')})
**Disease:** {disease_name}

### Analysis Summary
This is a **DEMO ANALYSIS** for testing purposes. In a real scenario, this analysis would be generated by a Large Language Model using comprehensive biological data.

### Biological Context
The gene {gene_symbol} has been studied extensively in relation to {disease_name}. Based on the available data:

1. **Molecular Function**: The gene product plays important roles in cellular processes
2. **Disease Association**: Multiple studies have investigated the relationship with {disease_name}
3. **Clinical Relevance**: Mutations or expression changes may contribute to disease pathogenesis

### Evidence Assessment
- Literature evidence: Moderate to strong
- Experimental validation: Available in model systems
- Clinical studies: Ongoing research
- Therapeutic implications: Potential target for intervention

### Conclusion
The correlation between {gene_symbol} and {disease_name} appears to be biologically plausible and supported by available evidence. Further research would strengthen this association.

**Note**: This is a demonstration analysis. Real analysis requires valid API keys and access to current scientific databases.

CORRELATION_SCORE: 0.75"""

        return analysis, 0.75

    def _extract_correlation_score(self, analysis_text: str) -> Optional[float]:
        """Extract correlation score from analysis text."""
        try:
            # Use regex to find the correlation score
            pattern = r'CORRELATION_SCORE:\s*([0-9]*\.?[0-9]+)'
            match = re.search(pattern, analysis_text)
            if match:
                return float(match.group(1))
        except (ValueError, AttributeError):
            pass
        return None


def get_available_models() -> Dict[str, List[str]]:
    """Get available models for each provider."""
    return {
        LLMProvider.OPENAI: [model.value for model in OpenAIModel],
        LLMProvider.ANTHROPIC: [model.value for model in AnthropicModel],
    }


def get_default_model(provider: LLMProvider) -> str:
    """Get default model for a provider."""
    defaults: Dict[LLMProvider, str] = {
        LLMProvider.OPENAI: OpenAIModel.GPT_4O_MINI.value,
        LLMProvider.ANTHROPIC: AnthropicModel.CLAUDE_3_HAIKU.value,
    }
    return defaults.get(provider, OpenAIModel.GPT_4O_MINI.value)
