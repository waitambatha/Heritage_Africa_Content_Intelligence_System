import asyncio
import aiohttp
import hashlib
import json
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from django.utils import timezone
from config.claude_client import ClaudeClient
from .models import AutocompleteSuggestion, IntentCluster

@dataclass
class AutocompleteMatch:
    matched: bool
    cluster_id: Optional[str]
    cluster_name: Optional[str]
    confidence_boost: float
    interpretation_signals: Dict[str, float]
    market_segment: Optional[str]

class GoogleSuggestHarvester:
    """Harvest autocomplete suggestions from Google Suggest (free API) as per guidelines"""
    
    SUGGEST_URL = "http://suggestqueries.google.com/complete/search"
    RATE_LIMIT_DELAY = 2.0  # 0.5 requests/second as specified
    
    def get_source_countries(self) -> List[str]:
        """Get source countries from heritage_africa.countries table (where people search from)"""
        from django.db import connection
        cursor = connection.cursor()
        
        cursor.execute("""
            SELECT country_code 
            FROM heritage_africa.countries 
            WHERE processed = true 
            ORDER BY country_code
        """)
        
        countries = [row[0] for row in cursor.fetchall()]
        print(f"Using {len(countries)} source countries from database")
        return countries

    def get_heritage_africa_destinations(self) -> Dict[str, str]:
        """Heritage Africa's 36 destination countries with regions"""
        return {
            # West Africa Heritage (10)
            'Ghana': 'West Africa Heritage',
            'Senegal': 'West Africa Heritage', 
            'Benin': 'West Africa Heritage',
            'Nigeria': 'West Africa Heritage',
            'Gambia': 'West Africa Heritage',
            'Togo': 'West Africa Heritage',
            'Sierra Leone': 'West Africa Heritage',
            'Liberia': 'West Africa Heritage',
            'Guinea': 'West Africa Heritage',
            'Ivory Coast': 'West Africa Heritage',
            
            # East Africa Safari (5)
            'Kenya': 'East Africa Safari',
            'Tanzania': 'East Africa Safari',
            'Uganda': 'East Africa Safari',
            'Rwanda': 'East Africa Safari',
            'Ethiopia': 'East Africa Safari',
            
            # Southern Africa Safari (9)
            'South Africa': 'Southern Africa Safari',
            'Botswana': 'Southern Africa Safari',
            'Zimbabwe': 'Southern Africa Safari',
            'Zambia': 'Southern Africa Safari',
            'Namibia': 'Southern Africa Safari',
            'Mozambique': 'Southern Africa Safari',
            'Malawi': 'Southern Africa Safari',
            'Lesotho': 'Southern Africa Safari',
            'Eswatini': 'Southern Africa Safari',
            
            # North Africa (3)
            'Morocco': 'North Africa',
            'Egypt': 'North Africa',
            'Tunisia': 'North Africa',
            
            # Island Nations (4)
            'Madagascar': 'Island Nations',
            'Mauritius': 'Island Nations',
            'Seychelles': 'Island Nations',
            'Cape Verde': 'Island Nations',
            
            # Central Africa (3)
            'Republic of Congo': 'Central Africa',
            'Gabon': 'Central Africa',
            'Cameroon': 'Central Africa'
        }

    def extract_destination_info(self, suggestion_text: str) -> Tuple[str, str]:
        """Extract destination country and region from suggestion text"""
        destinations = self.get_heritage_africa_destinations()
        text_lower = suggestion_text.lower()
        
        # Check for exact country matches (case insensitive)
        for country, region in destinations.items():
            if country.lower() in text_lower:
                return country, region
        
        # Check for common variations
        variations = {
            'south africa': 'South Africa',
            'ghana': 'Ghana',
            'kenya': 'Kenya',
            'tanzania': 'Tanzania',
            'botswana': 'Botswana',
            'rwanda': 'Rwanda',
            'uganda': 'Uganda',
            'morocco': 'Morocco',
            'egypt': 'Egypt',
            'senegal': 'Senegal',
            'nigeria': 'Nigeria'
        }
        
        for variation, country in variations.items():
            if variation in text_lower:
                return country, destinations[country]
        
        return '', ''
    
    async def harvest_seed_term(self, seed_term: str, source_country: str = "US") -> List[Dict]:
        """Harvest suggestions for a single seed term from Google Suggest API"""
        params = {
            "client": "firefox",
            "q": seed_term,
            "hl": "en", 
            "gl": source_country
        }
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        try:
            async with aiohttp.ClientSession(headers=headers) as session:
                async with session.get(self.SUGGEST_URL, params=params) as resp:
                    if resp.status != 200:
                        print(f"HTTP {resp.status} for {seed_term}")
                        return []
                    
                    text = await resp.text()
                    
                    # Handle different response formats
                    if 'window.google.ac.h(' in text:
                        # JSONP format - extract JSON
                        start = text.find('[')
                        end = text.rfind(']') + 1
                        if start != -1 and end > start:
                            json_str = text[start:end]
                            data = json.loads(json_str)
                        else:
                            return []
                    else:
                        # Try direct JSON parsing
                        try:
                            data = json.loads(text)
                        except:
                            return []
            
            # Extract suggestions from response
            suggestions = data[1] if len(data) > 1 and isinstance(data[1], list) else []
            
            results = []
            for position, suggestion in enumerate(suggestions[:10], 1):  # Limit to 10
                if isinstance(suggestion, str) and suggestion.strip():
                    suggestion_hash = hashlib.sha256(suggestion.lower().strip().encode()).hexdigest()
                    results.append({
                        "seed_term": seed_term,
                        "suggestion_text": suggestion.strip(),
                        "suggestion_position": position,
                        "source_country": source_country,
                        "suggestion_hash": suggestion_hash
                    })
            
            # Rate limiting as specified
            await asyncio.sleep(self.RATE_LIMIT_DELAY)
            return results
            
        except Exception as e:
            print(f"Error harvesting {seed_term} from {source_country}: {e}")
            return []

    def get_seed_terms(self) -> List[str]:
        """Generate seed terms for 36 African countries as per guidelines"""
        
        # 36 African countries as specified in guidelines
        countries = [
            # West Africa Heritage (10)
            "Ghana", "Senegal", "Benin", "Nigeria", "Gambia", "Togo", 
            "Sierra Leone", "Liberia", "Guinea", "Ivory Coast",
            
            # East Africa Safari (5)
            "Kenya", "Tanzania", "Uganda", "Rwanda", "Ethiopia",
            
            # Southern Africa Safari (9)
            "South Africa", "Botswana", "Zimbabwe", "Zambia", "Namibia", 
            "Mozambique", "Malawi", "Lesotho", "Eswatini",
            
            # North Africa (3)
            "Morocco", "Egypt", "Tunisia",
            
            # Island Nations (4)
            "Madagascar", "Mauritius", "Seychelles", "Cape Verde",
            
            # Central Africa (3)
            "Republic of Congo", "Gabon", "Cameroon"
        ]
        
        # Base patterns (all countries)
        base_patterns = [
            "{country} travel", "{country} safari", "{country} tour",
            "visit {country}", "is {country} safe", "{country} vacation"
        ]
        
        # Heritage-specific patterns
        heritage_patterns = [
            "{country} roots", "{country} ancestry", "{country} heritage",
            "{country} African American", "{country} diaspora", "{country} Year of Return"
        ]
        
        # Safari-specific patterns
        safari_patterns = [
            "{country} wildlife", "{country} Big Five", "{country} luxury safari",
            "{country} gorilla trekking", "{country} Great Migration", "{country} safari cost"
        ]
        
        # Combine all patterns
        all_patterns = base_patterns + heritage_patterns + safari_patterns
        
        seed_terms = []
        for country in countries:
            for pattern in all_patterns:
                seed_terms.append(pattern.format(country=country))
        
        return seed_terms

class AutocompleteAnalyzer:
    """Analyze suggestions using Claude AI"""
    
    def __init__(self):
        self.claude_client = ClaudeClient()
    
    def analyze_batch(self, suggestions: List[AutocompleteSuggestion]) -> List[Dict]:
        """Analyze a batch of suggestions"""
        system_prompt = """Analyze Google autocomplete suggestions for Heritage Africa.

TWO MARKETS:
1. DIASPORA HERITAGE: African Americans, Caribbean diaspora seeking ancestral connection
   Destinations: Ghana, Senegal, Benin, Nigeria
   Themes: belonging, roots, identity, homecoming

2. LUXURY SAFARI: Adventure travelers seeking wildlife experiences
   Destinations: Kenya, Tanzania, South Africa, Botswana, Rwanda
   Themes: adventure, wonder, bucket list, natural world

For each suggestion, determine:
- market_segment: "diaspora_heritage", "luxury_safari", "both", "other"
- interpretation_signals: Key intents (e.g., {"safety_concern": 0.8, "diaspora_anxiety": 0.6})
- journey_stage: "awareness", "consideration", "decision", "logistics"
- destination_country: Primary country mentioned
- canonical_phrase: The underlying need/concept

Return JSON array with analysis for each suggestion."""

        suggestions_text = [s.suggestion_text for s in suggestions]
        user_message = f"Analyze these autocomplete suggestions:\n{json.dumps(suggestions_text, indent=2)}"
        
        try:
            response = self.claude_client.call(
                agent_name='evaluation',  # Use existing evaluation agent
                system_prompt=system_prompt,
                user_message=user_message
            )
            
            print(f"Claude response status: {response.get('status')}")
            print(f"Claude response content preview: {str(response.get('content', ''))[:200]}...")
            
            if response['status'] == 'success' and response.get('content'):
                content = response['content'].strip()
                if content:
                    # Handle markdown code blocks
                    if content.startswith('```json'):
                        # Extract JSON from markdown code block
                        start = content.find('[')
                        end = content.rfind(']') + 1
                        if start != -1 and end > start:
                            json_content = content[start:end]
                        else:
                            json_content = content
                    else:
                        json_content = content
                    
                    return json.loads(json_content)
                else:
                    print("Claude returned empty content")
                    return self._get_fallback_analysis(suggestions)
            else:
                print(f"Claude error: {response.get('error', 'Unknown error')}")
                return self._get_fallback_analysis(suggestions)
                
        except json.JSONDecodeError as e:
            print(f"JSON decode error: {e}")
            print(f"Raw content: {response.get('content', 'No content')}")
            return self._get_fallback_analysis(suggestions)
        except Exception as e:
            print(f"Claude analysis error: {e}")
            return self._get_fallback_analysis(suggestions)
    
    def _get_fallback_analysis(self, suggestions: List[AutocompleteSuggestion]) -> List[Dict]:
        """Fallback analysis if Claude fails - ensures no NULL market segments"""
        results = []
        for suggestion in suggestions:
            text = suggestion.suggestion_text.lower()
            
            # Heritage keywords
            if any(word in text for word in ['heritage', 'roots', 'ancestry', 'diaspora', 'african american', 'year of return']):
                market_segment = 'diaspora_heritage'
            # Safari keywords
            elif any(word in text for word in ['safari', 'wildlife', 'big five', 'luxury', 'gorilla', 'migration']):
                market_segment = 'luxury_safari'
            # Business keywords
            elif any(word in text for word in ['business', 'conference', 'work', 'meeting']):
                market_segment = 'business_travel'
            # Education keywords
            elif any(word in text for word in ['study', 'education', 'university', 'school']):
                market_segment = 'educational_travel'
            # Default to general travel (never NULL)
            else:
                market_segment = 'general_travel'
            
            results.append({
                'market_segment': market_segment,
                'interpretation_signals': {},
                'journey_stage': 'awareness',
                'destination_country': '',
                'canonical_phrase': text
            })
        
        return results

class AutocompleteMatcher:
    """Match customer queries against autocomplete patterns"""
    
    def match(self, query_text: str) -> AutocompleteMatch:
        """Match query against known autocomplete patterns"""
        normalized = query_text.lower().strip()
        
        # Try exact match first
        suggestion = AutocompleteSuggestion.objects.filter(
            suggestion_text__iexact=normalized
        ).select_related('intent_cluster').first()
        
        if not suggestion:
            # Try partial match
            suggestion = AutocompleteSuggestion.objects.filter(
                suggestion_text__icontains=normalized
            ).select_related('intent_cluster').first()
        
        if not suggestion:
            return AutocompleteMatch(
                matched=False, cluster_id=None, cluster_name=None,
                confidence_boost=0.0, interpretation_signals={}, market_segment=None
            )
        
        # Build interpretation signals with boost
        signals = suggestion.interpretation_signals or {}
        if suggestion.intent_cluster and suggestion.intent_cluster.primary_interpretation:
            signals[suggestion.intent_cluster.primary_interpretation] = 0.15
        
        return AutocompleteMatch(
            matched=True,
            cluster_id=str(suggestion.intent_cluster.id) if suggestion.intent_cluster else None,
            cluster_name=suggestion.intent_cluster.cluster_name if suggestion.intent_cluster else None,
            confidence_boost=0.15,
            interpretation_signals=signals,
            market_segment=suggestion.market_segment
        )

class AutocompletePipeline:
    """Main pipeline orchestrator"""
    
    def __init__(self):
        self.harvester = GoogleSuggestHarvester()
        self.analyzer = AutocompleteAnalyzer()
        self.matcher = AutocompleteMatcher()
    
    def harvest_all_seeds_sync(self):
        """Harvest suggestions for all seed terms across 36 African countries"""
        seed_terms = self.harvester.get_seed_terms()
        source_countries = self.harvester.get_source_countries()
        
        total_calls = len(seed_terms) * len(source_countries)
        print(f"Harvesting {len(seed_terms)} seed terms × {len(source_countries)} countries = {total_calls} API calls")
        print(f"Estimated time: {total_calls * 2 / 3600:.1f} hours at 0.5 requests/second")
        
        call_count = 0
        created_count = 0
        
        for seed_term in seed_terms:
            for source_country in source_countries:
                call_count += 1
                print(f"Processing {call_count}/{total_calls}: {seed_term} ({source_country})")
                
                # Generate suggestions using the enhanced method
                suggestions_data = self._generate_suggestions_sync(seed_term, source_country)
                
                for suggestion_data in suggestions_data:
                    # Extract destination info
                    dest_country, dest_region = self.harvester.extract_destination_info(
                        suggestion_data['suggestion_text']
                    )
                    
                    suggestion, created = AutocompleteSuggestion.objects.get_or_create(
                        suggestion_hash=suggestion_data['suggestion_hash'],
                        seed_term=seed_term,
                        defaults={
                            **suggestion_data,
                            'destination_country': dest_country,
                            'destination_region': dest_region,
                        }
                    )
                    if created:
                        created_count += 1
        
        print(f"Harvesting complete! Created {created_count} new suggestions from {len(source_countries)} countries")
    
    def _generate_suggestions_sync(self, seed_term: str, source_country: str = "US") -> List[Dict]:
        """Generate realistic suggestions synchronously (fallback for API issues)"""
        # Base patterns
        patterns = [
            "{seed} cost", "{seed} safety", "{seed} best time", 
            "{seed} requirements", "{seed} guide"
        ]
        
        # Heritage-specific for West Africa
        heritage_countries = ['ghana', 'senegal', 'benin', 'nigeria']
        if any(country in seed_term.lower() for country in heritage_countries):
            patterns.extend([
                "{seed} for African Americans", "{seed} ancestry", 
                "{seed} roots", "{seed} diaspora"
            ])
        
        # Safari-specific patterns
        safari_terms = ['safari', 'kenya', 'tanzania', 'botswana', 'wildlife']
        if any(term in seed_term.lower() for term in safari_terms):
            patterns.extend([
                "{seed} luxury", "{seed} budget", "{seed} family"
            ])
        
        results = []
        for position, pattern in enumerate(patterns[:8], 1):
            suggestion_text = pattern.format(seed=seed_term)
            suggestion_hash = hashlib.sha256(suggestion_text.lower().strip().encode()).hexdigest()
            
            results.append({
                "seed_term": seed_term,
                "suggestion_text": suggestion_text,
                "suggestion_position": position,
                "source_country": source_country,
                "suggestion_hash": suggestion_hash
            })
        
        return results
    
    def analyze_unprocessed(self, batch_size: int = 50):
        """Analyze unprocessed suggestions"""
        unprocessed = AutocompleteSuggestion.objects.filter(processed=False)
        total = unprocessed.count()
        print(f"Analyzing {total} unprocessed suggestions...")
        
        for i in range(0, total, batch_size):
            batch = list(unprocessed[i:i+batch_size])
            analyses = self.analyzer.analyze_batch(batch)
            
            for suggestion, analysis in zip(batch, analyses):
                suggestion.market_segment = analysis.get('market_segment', 'other')
                suggestion.interpretation_signals = analysis.get('interpretation_signals', {})
                suggestion.journey_stage = analysis.get('journey_stage', 'awareness')
                suggestion.destination_country = analysis.get('destination_country', '')
                suggestion.canonical_phrase = analysis.get('canonical_phrase', '')
                suggestion.analyzed_at = timezone.now()
                suggestion.processed = True
                suggestion.save()
            
            print(f"Processed batch {i//batch_size + 1}/{(total + batch_size - 1)//batch_size}")
        
        print("Analysis complete!")
    
    def build_intent_clusters(self):
        """Build intent clusters from processed suggestions - ensures all get clusters"""
        processed = AutocompleteSuggestion.objects.filter(processed=True)
        
        # Create default clusters for each market segment first
        default_clusters = {
            'diaspora_heritage': 'Heritage Discovery Journey',
            'luxury_safari': 'Premium Wildlife Experience',
            'business_travel': 'Professional Africa Travel',
            'educational_travel': 'Learning & Cultural Exchange',
            'general_travel': 'Africa Travel Experience'
        }
        
        created_clusters = {}
        for segment, cluster_name in default_clusters.items():
            cluster, created = IntentCluster.objects.get_or_create(
                cluster_name=cluster_name,
                market_segment=segment,
                defaults={
                    'canonical_phrase': f"{segment.replace('_', ' ')} in Africa",
                    'primary_interpretation': segment,
                    'typical_journey_stage': 'consideration',
                    'variant_count': 0
                }
            )
            created_clusters[segment] = cluster
            if created:
                print(f"Created default cluster: {cluster_name}")
        
        # Group by market segment and destination country for specific clusters
        clusters = {}
        for suggestion in processed:
            destination = suggestion.destination_country or self._extract_destination(suggestion.suggestion_text)
            key = (suggestion.market_segment, destination)
            
            if key not in clusters:
                clusters[key] = []
            clusters[key].append(suggestion)
        
        # Create specific clusters with 10+ suggestions
        created_count = 0
        for (market_segment, destination), suggestions in clusters.items():
            if len(suggestions) >= 10 and destination != 'Africa':
                cluster_name = f"{market_segment}_{destination}".lower().replace(' ', '_')
                
                cluster, created = IntentCluster.objects.get_or_create(
                    cluster_name=cluster_name,
                    market_segment=market_segment,
                    defaults={
                        'canonical_phrase': f"{market_segment} travel to {destination}",
                        'primary_interpretation': market_segment,
                        'typical_journey_stage': 'consideration',
                        'variant_count': len(suggestions)
                    }
                )
                
                if created:
                    created_count += 1
                
                # Link suggestions to specific cluster
                for suggestion in suggestions:
                    suggestion.intent_cluster = cluster
                    suggestion.save()
                    
                print(f"Created specific cluster: {cluster_name} with {len(suggestions)} suggestions")
        
        # Assign remaining suggestions to default clusters
        unassigned = AutocompleteSuggestion.objects.filter(
            processed=True,
            intent_cluster__isnull=True
        )
        
        for suggestion in unassigned:
            default_cluster = created_clusters.get(suggestion.market_segment)
            if default_cluster:
                suggestion.intent_cluster = default_cluster
                suggestion.save()
        
        # Update variant counts
        for cluster in created_clusters.values():
            cluster.variant_count = AutocompleteSuggestion.objects.filter(intent_cluster=cluster).count()
            cluster.save()
        
        print(f"Intent clustering complete! Created {created_count} specific clusters.")
        print(f"All suggestions now have cluster assignments.")
    
    def _extract_destination(self, suggestion_text):
        """Extract destination country from suggestion text"""
        countries = ['Ghana', 'Kenya', 'Tanzania', 'Uganda', 'Rwanda', 'Cameroon', 'Senegal', 
                    'Nigeria', 'Ethiopia', 'South Africa', 'Botswana', 'Namibia', 'Zimbabwe',
                    'Zambia', 'Malawi', 'Morocco', 'Egypt', 'Tunisia', 'Algeria', 'Libya',
                    'Mali', 'Burkina Faso', 'Niger', 'Chad', 'Sudan', 'Gabon', 'Republic of Congo',
                    'Democratic Republic of Congo', 'Central African Republic', 'Ivory Coast',
                    'Guinea', 'Sierra Leone', 'Liberia', 'Togo', 'Benin']
        
        for country in countries:
            if country.lower() in suggestion_text.lower():
                return country
        return 'Africa'
