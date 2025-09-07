from typing import Dict, Any, Optional

import httpx
from loguru import logger


class OpenTargetsService:
    """Service for interacting with OpenTargets API."""

    BASE_URL = 'https://api.platform.opentargets.org/api/v4/graphql'

    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0)

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()

    async def search_gene(self, gene_name: str) -> Optional[Dict[str, Any]]:
        """Search for gene information by name."""
        query = """
        query searchGene($queryString: String!) {
          search(queryString: $queryString, entityNames: ["target"]) {
            hits {
              id
              name
              description
              category
              entity
              highlights
            }
          }
        }
        """

        variables = {'queryString': gene_name}

        try:
            response = await self.client.post(self.BASE_URL, json={'query': query, 'variables': variables})
            response.raise_for_status()
            data = response.json()

            if 'errors' in data:
                logger.error(f'OpenTargets API error: {data["errors"]}')
                return None

            hits = data.get('data', {}).get('search', {}).get('hits', [])
            if hits:
                return dict(hits[0])  # Return first match

        except Exception as e:
            logger.error(f'Error searching gene {gene_name}: {e}')

        return None

    async def search_disease(self, disease_name: str) -> Optional[Dict[str, Any]]:
        """Search for disease information by name."""
        query = """
        query searchDisease($queryString: String!) {
          search(queryString: $queryString, entityNames: ["disease"]) {
            hits {
              id
              name
              description
              category
              entity
              highlights
            }
          }
        }
        """

        variables = {'queryString': disease_name}

        try:
            response = await self.client.post(self.BASE_URL, json={'query': query, 'variables': variables})
            response.raise_for_status()
            data = response.json()

            if 'errors' in data:
                logger.error(f'OpenTargets API error: {data["errors"]}')
                return None

            hits = data.get('data', {}).get('search', {}).get('hits', [])
            if hits:
                return dict(hits[0])  # Return first match

        except Exception as e:
            logger.error(f'Error searching disease {disease_name}: {e}')

        return None

    async def get_gene_disease_associations(
        self, gene_id: str, disease_id: str, size: int = 10
    ) -> Optional[Dict[str, Any]]:
        """Get associations between a gene and disease using correct GraphQL query."""
        # Use the correct GraphQL query format from OpenTargets documentation
        query = """
        query targetDiseaseEvidence($ensemblId: String!, $efoId: String!, $size: Int!) {
          disease(efoId: $efoId) {
            id
            name
            evidences(ensemblIds: [$ensemblId], size: $size) {
              count
              rows {
                disease {
                  id
                  name
                }
                target {
                  id
                  approvedSymbol
                  approvedName
                }
                score
                datasourceScores {
                  id
                  score
                }
              }
            }
          }
        }
        """

        variables = {'ensemblId': gene_id, 'efoId': disease_id, 'size': size}

        try:
            response = await self.client.post(self.BASE_URL, json={'query': query, 'variables': variables})
            response.raise_for_status()
            data = response.json()

            if 'errors' in data:
                logger.error(f'OpenTargets GraphQL errors: {data["errors"]}')
                return self._get_fallback_associations()

            # Extract data in expected format
            disease_data = data.get('data', {}).get('disease')
            if not disease_data:
                logger.warning(f'No disease data found for {disease_id}')
                return self._get_fallback_associations()

            evidences = disease_data.get('evidences', {})
            result = {'associatedTargets': {'count': evidences.get('count', 0), 'rows': evidences.get('rows', [])}}

            return result

        except Exception as e:
            logger.warning(f'GraphQL query failed for {gene_id} and {disease_id}: {e}')
            return self._get_fallback_associations()

    def _get_fallback_associations(self) -> Dict[str, Any]:
        """Return fallback data structure when associations fail."""
        return {'associatedTargets': {'count': 0, 'rows': []}}

    async def get_comprehensive_gene_disease_data(self, gene_name: str, disease_name: str) -> Dict[str, Any]:
        """Get comprehensive data for gene-disease analysis."""
        result: Dict[str, Any] = {'gene': None, 'disease': None, 'associations': None, 'error': None}

        try:
            # Search for gene and disease
            gene_data = await self.search_gene(gene_name)
            disease_data = await self.search_disease(disease_name)

            if not gene_data:
                result['error'] = f'Gene "{gene_name}" not found'
                return result

            if not disease_data:
                result['error'] = f'Disease "{disease_name}" not found'
                return result

            result['gene'] = gene_data
            result['disease'] = disease_data

            # Get associations if both found
            gene_id = gene_data.get('id')
            disease_id = disease_data.get('id')

            if gene_id and disease_id:
                associations = await self.get_gene_disease_associations(gene_id, disease_id)
                result['associations'] = associations
            else:
                # Even if associations fail, we can still do analysis with gene/disease data
                logger.warning(f'Could not get associations - gene_id: {gene_id}, disease_id: {disease_id}')

        except Exception as e:
            logger.error(f'Error in comprehensive analysis: {e}')
            result['error'] = str(e)

        return result
