import random
import time

def run_seo_audit(url: str):
    """
    Simulates a comprehensive SEO audit with Expert-level metrics.
    Includes: Core Web Vitals, Schema Validation, Content Analysis.
    """
    
    # Simulate advanced scanning
    time.sleep(2.0) 
    
    # Randomize base metrics for demo realism
    lcp = round(random.uniform(0.8, 3.5), 2)  # Largest Contentful Paint
    cls = round(random.uniform(0.0, 0.25), 3) # Cumulative Layout Shift
    fid = random.randint(10, 300)             # First Input Delay
    
    score = 100
    issues = []
    
    # 1. Core Web Vitals Logic
    cw_score = 100
    if lcp > 2.5: 
        cw_score -= 20
        issues.append({"severity": "high", "category": "Speed", "check": "LCP (Loading Speed)", "message": f"LCP is {lcp}s (Target < 2.5s). Optimize images."})
    if cls > 0.1: 
        cw_score -= 15
        issues.append({"severity": "medium", "category": "Experience", "check": "CLS (Visual Stability)", "message": f"CLS is {cls}. Elements are shifting during load."})
    
    # 2. Schema / Technical
    has_schema = random.choice([True, False])
    if not has_schema:
        score -= 10
        issues.append({"severity": "medium", "category": "Technical", "check": "Schema Markup", "message": "No JSON-LD Product schema detected. Rich snippets won't appear."})
    
    # 3. Content & Meta
    title_length = random.randint(30, 80)
    if title_length < 40:
        score -= 10
        issues.append({"severity": "high", "category": "Content", "check": "Title Tag Too Short", "message": f"Title is only {title_length} chars. Missed keyword opportunity."})
    
    # Calculate Final Score
    final_score = int((score + cw_score) / 2)
    
    # Domain Authority & Backlinks (Simulated)
    da = random.randint(20, 65) if "myshop" in url else random.randint(40, 90)
    backlinks = random.randint(100, 5000)

    return {
        "url": url,
        "score": final_score,
        "health": "Excellent" if final_score > 90 else "Fair" if final_score > 70 else "Critical",
        "domain_authority": da,
        "backlinks": backlinks,
        "metrics": {
            "lcp": f"{lcp}s",
            "cls": cls,
            "fid": f"{fid}ms",
            "mobile_friendly": True,
            "ssl": True
        },
        "content_analysis": {
            "title_length": title_length,
            "keywords": ["prescripto", "ai", "enterprise", "software"],
            "keyword_density": "2.4%"
        },
        "issues": issues
    }

def run_competitor_analysis(my_url: str, competitor_url: str):
    """
    Simulates a side-by-side comparison.
    """
    my_audit = run_seo_audit(my_url)
    comp_audit = run_seo_audit(competitor_url)
    
    # Determine winner
    my_score = my_audit['score']
    comp_score = comp_audit['score']
    
    winner = "Me" if my_score >= comp_score else "Competitor"
    diff = abs(my_score - comp_score)
    
    return {
        "winner": winner,
        "diff": diff,
        "me": {
            "url": my_url,
            "score": my_score,
            "da": my_audit['domain_authority'],
            "lcp": my_audit['metrics']['lcp']
        },
        "competitor": {
            "url": competitor_url,
            "score": comp_score,
            "da": comp_audit['domain_authority'],
            "lcp": comp_audit['metrics']['lcp']
        },
        "insight": f"You are leading by {diff} points!" if winner == "Me" else f"Competitor is ahead by {diff} points. Focus on LCP to catch up."
    }

def generate_optimized_meta(product_name: str, keyword: str):
    """
    Simulates AI generation of Meta Tags.
    """
    time.sleep(1.0)
    return {
        "title": f"Buy {product_name} | Best Price & Fast Shipping - Prescripto",
        "description": f"Shop {product_name} at the best price. Rated #1 for {keyword}. Free shipping on orders over $50. Limited stock available.",
        "reasoning": "Includes target keyword early, mentions USP (Free Shipping), and creates urgency."
    }
