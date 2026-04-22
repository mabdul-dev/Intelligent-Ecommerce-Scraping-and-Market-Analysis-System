#!/usr/bin/env python3
"""
Amazon Brand Intelligence Scraper
==================================

Professional tool for extracting comprehensive brand intelligence from Amazon stores.

✨ KEY FEATURES:
- 🔍 Multi-Source Intelligence: Google Maps, Instagram, DuckDuckGo, Amazon
- 📊 Complete Product Analysis: Total count, high-review products (>5K reviews)
- 📞 Contact Extraction: Emails, phones, official websites
- 🔗 Social Media Discovery: Instagram, Facebook, Twitter, LinkedIn, YouTube, etc.
- 🤖 Anti-Bot Detection: Human-like delays, user-agent spoofing, navigator override
- ⚡ Smart Fallbacks: Handles timeouts gracefully with alternative extraction methods

📋 USAGE:
    python3 amazon_brand_scraper.py

🔧 REQUIREMENTS:
    - Python 3.8+
    - playwright (install: pip install playwright)
    - Chromium browser (install: playwright install chromium)

📦 QUICK SETUP:
    pip install playwright
    playwright install chromium
    python3 amazon_brand_scraper.py

© 2025 - Amazon Brand Intelligence Tool v2.0
"""

import re
import sys
import random
import time
from typing import List, Dict
from urllib.parse import quote_plus


def human_delay(min_ms=1000, max_ms=3000):
    """Add random human-like delay"""
    time.sleep(random.uniform(min_ms/1000, max_ms/1000))


def find_stores(keyword: str, headless: bool = True) -> List[Dict[str, str]]:
    """
    Search Amazon for stores matching the keyword.
    Returns list of dicts with 'name' and 'url' keys.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Error: Playwright is required.")
        print("Install with: pip install playwright && playwright install")
        sys.exit(1)
    
    stores = []
    seen_urls = set()
    keyword_lower = keyword.lower()
    
    print(f"\nSearching Amazon for '{keyword}' stores...")
    
    with sync_playwright() as p:
        # Launch with anti-detection settings
        browser = p.chromium.launch(
            headless=headless,
            args=[
                '--disable-blink-features=AutomationControlled',  # Hide automation
                '--disable-dev-shm-usage',
                '--disable-web-security',
                '--disable-features=IsolateOrigins,site-per-process',
            ]
        )
        
        # Create context with realistic settings
        context = browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            viewport={'width': 1920, 'height': 1080},
            locale='en-US',
            timezone_id='America/New_York',
            permissions=[],
            color_scheme='light'
        )
        
        # Add extra stealth scripts
        context.add_init_script("""
            // Overwrite the navigator.webdriver property
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            
            // Overwrite the navigator.plugins to avoid being empty
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
            
            // Overwrite the navigator.languages to avoid being empty
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en']
            });
            
            // Chrome property
            window.chrome = {
                runtime: {}
            };
        """)
        
        page = context.new_page()
        page.set_viewport_size({"width": 1920, "height": 1080})
        
        try:
            # Step 1: Search Amazon
            search_url = f"https://www.amazon.com/s?k={quote_plus(keyword)}"
            print("Loading search results...")
            
            try:
                page.goto(search_url, timeout=60000, wait_until='domcontentloaded')
                human_delay(2000, 4000)  # Human-like delay
            except Exception as e:
                print(f"  Warning: Timeout or error loading Amazon: {str(e)[:50]}")
                print("  Amazon may be rate-limiting. Try again in a few minutes.")
                browser.close()
                return stores
            
            # Check if Amazon is showing CAPTCHA (look for specific CAPTCHA page indicators)
            html_content = page.content().lower()
            page_text = page.evaluate("document.body.innerText").lower()
            
            # More specific CAPTCHA detection - only trigger on actual CAPTCHA pages
            is_captcha = False
            captcha_indicators = [
                'enter the characters you see below',
                'type the characters you see in this image',
                'sorry, we just need to make sure you\'re not a robot',
                'enter the characters you see in the picture'
            ]
            
            for indicator in captcha_indicators:
                if indicator in page_text:
                    is_captcha = True
                    break
            
            # Also check for captcha + unusual traffic combination
            if 'captcha' in page_text and 'unusual traffic' in page_text:
                is_captcha = True
            
            if is_captcha:
                print("  ⚠ Amazon CAPTCHA detected!")
                print("  The browser will stay open - please solve the CAPTCHA manually.")
                print("  After solving it, press Enter here to continue...")
                
                try:
                    input("  Press Enter after solving CAPTCHA (or Ctrl+C to quit): ")
                    # Refresh page content after CAPTCHA
                    page_text = page.evaluate("document.body.innerText").lower()
                    
                    # Check again
                    still_captcha = False
                    for indicator in captcha_indicators:
                        if indicator in page_text:
                            still_captcha = True
                            break
                    
                    # Also check for captcha + unusual traffic combination
                    if 'captcha' in page_text and 'unusual traffic' in page_text:
                        still_captcha = True
                    
                    if still_captcha:
                        print("  ✗ CAPTCHA still present. Exiting.")
                        browser.close()
                        return stores
                    else:
                        print("  ✓ CAPTCHA solved! Continuing...")
                except KeyboardInterrupt:
                    print("\n  Cancelled by user.")
                    browser.close()
                    return stores
            
            # Step 2: Scroll to load all content (with human-like behavior)
            print("Scrolling to load all results...")
            for i in range(8):
                # Random scroll position
                scroll_amount = random.randint(500, 1500)
                page.evaluate(f"window.scrollBy(0, {scroll_amount})")
                human_delay(800, 1500)  # Variable delay
            
            # Step 3: Extract store links from search page
            html = page.content()
            store_links_in_search = re.findall(r'href="(/stores/[^"]+)"', html)
            
            if store_links_in_search:
                print(f"Found {len(set(store_links_in_search))} store link(s) in search results.")
            else:
                print("No /stores/ links found in search results HTML.")
            
            # Step 4: Visit each store link and get details
            for store_path in set(store_links_in_search):
                # Clean the store path - remove query params and any extra characters
                clean_path = store_path.split('?')[0].split('#')[0].strip()
                store_url = f"https://www.amazon.com{clean_path}"
                
                if store_url in seen_urls:
                    continue
                
                seen_urls.add(store_url)
                
                try:
                    page.goto(store_url, timeout=30000)  # Increased from 15s to 30s
                    page.wait_for_timeout(2000)  # Increased from 1s to 2s
                    
                    # Get store name from the page
                    store_name = get_store_name(page)
                    
                    # Filter: only include if keyword matches
                    if store_name and keyword_lower in store_name.lower():
                        stores.append({'name': store_name, 'url': store_url})
                    elif keyword_lower in store_url.lower():
                        stores.append({'name': store_name or 'Store', 'url': store_url})
                        
                except Exception as e:
                    continue
            
            # Step 5: If no stores found in search, check product pages
            if not stores:
                print("No stores found in search results.")
                print("Checking product pages for store links...")
                
                # Get product links from search
                page.goto(search_url, timeout=60000, wait_until='domcontentloaded')
                page.wait_for_timeout(3000)
                
                for _ in range(5):
                    page.evaluate("window.scrollBy(0, window.innerHeight)")
                    page.wait_for_timeout(800)
                
                html = page.content()
                
                # Find product ASINs
                product_asins = re.findall(r'/dp/([A-Z0-9]{10})', html)
                data_asins = re.findall(r'data-asin="([A-Z0-9]{10})"', html)
                all_asins = list(set(product_asins + data_asins))[:10]  # Check first 10 products
                
                print(f"Checking {len(all_asins)} products...")
                
                if not all_asins:
                    print("  No product ASINs found. Amazon may be blocking requests.")
                    browser.close()
                    return stores
                
                for idx, asin in enumerate(all_asins, 1):
                    try:
                        product_url = f"https://www.amazon.com/dp/{asin}"
                        page.goto(product_url, timeout=30000)  # Increased from 12s to 30s
                        page.wait_for_timeout(2000)  # Increased from 1s to 2s
                        
                        # Find store links on product page
                        html = page.content()
                        
                        # Try to extract store name from "Visit the X Store" text on product page
                        product_page_store_name = None
                        visit_store_match = re.search(r'Visit the ([^<]+) Store', html, re.IGNORECASE)
                        if visit_store_match:
                            product_page_store_name = visit_store_match.group(1).strip()
                        
                        # Multiple patterns to find store links
                        product_store_links = []
                        
                        # Pattern 1: /stores/ URLs
                        stores_pattern = re.findall(r'href="(/stores/[^"]+)"', html)
                        product_store_links.extend(stores_pattern)
                        
                        # Pattern 2: Look for "Visit the ... Store" links
                        visit_store = re.findall(r'<a[^>]+href="([^"]*)"[^>]*>[^<]*Visit[^<]*Store[^<]*</a>', html, re.IGNORECASE)
                        product_store_links.extend(visit_store)
                        
                        # Pattern 3: Brand/seller links
                        brand_links = re.findall(r'href="(/[^"]*(?:seller|brand)[^"]*)"', html, re.IGNORECASE)
                        product_store_links.extend(brand_links[:2])  # Limit to first 2
                        
                        product_store_links = list(set(product_store_links))
                        
                        if product_store_links:
                            print(f"  Product {idx}: Found {len(product_store_links)} potential store link(s)")
                        else:
                            print(f"  Product {idx}: No store links found")
                        
                        for store_path in set(product_store_links):
                            # Clean and validate store path
                            if not store_path.startswith('/'):
                                continue
                                
                            store_url = f"https://www.amazon.com{store_path.split('?')[0]}"
                            
                            if store_url in seen_urls:
                                continue
                            
                            seen_urls.add(store_url)
                            
                            # Skip if not a store/brand page
                            if '/stores/' not in store_url and '/brand/' not in store_url:
                                continue
                            
                            # Extract store name from URL as fallback
                            url_store_name = None
                            if '/stores/' in store_url:
                                # Pattern: /stores/StoreName/page/...
                                match = re.search(r'/stores/([^/]+)/', store_url)
                                if match:
                                    url_store_name = match.group(1).replace('-', ' ').replace('_', ' ')
                            
                            try:
                                print(f"    Visiting: {store_url[:80]}...")
                                
                                # Try with wait_until='domcontentloaded' instead of full load
                                page.goto(store_url, timeout=30000, wait_until='domcontentloaded')
                                page.wait_for_timeout(2000)
                                
                                store_name = get_store_name(page)
                                
                                # Debug: Show what store was found
                                print(f"    → Found store: {store_name}")
                                
                                # Check if matches keyword
                                if store_name and keyword_lower in store_name.lower():
                                    stores.append({'name': store_name, 'url': store_url})
                                    print(f"    ✓ Match! Adding to results")
                                elif keyword_lower in store_url.lower():
                                    stores.append({'name': store_name or 'Store', 'url': store_url})
                                    print(f"    ✓ Match! Adding to results")
                                else:
                                    print(f"    ✗ No match (looking for '{keyword}')")
                                    
                            except Exception as e:
                                error_str = str(e)
                                if 'Timeout' in error_str or 'timeout' in error_str:
                                    print(f"    ⏱️  Timeout - trying alternative method...")
                                    
                                    # FALLBACK 1: Use store name from product page ("Visit the X Store")
                                    fallback_name = product_page_store_name or url_store_name
                                    
                                    if fallback_name:
                                        if keyword_lower in fallback_name.lower() or keyword_lower in store_url.lower():
                                            stores.append({'name': fallback_name, 'url': store_url})
                                            print(f"    ✓ Match found! Store: {fallback_name} (extracted from product page)")
                                        else:
                                            print(f"    ✗ No match (looking for '{keyword}', found '{fallback_name}')")
                                    else:
                                        print(f"    ✗ Could not extract store name from URL or product page")
                                else:
                                    print(f"    ✗ Error: {error_str[:50]}")
                                continue
                        
                        # Stop after finding some stores
                        if len(stores) >= 3:
                            print(f"\nFound {len(stores)} stores. Stopping search.")
                            break
                            
                    except Exception:
                        continue
            
        except Exception as e:
            print(f"Error during search: {e}")
        
        finally:
            browser.close()
    
    return stores


def get_store_name(page) -> str:
    """Extract store name from current page."""
    store_name = None
    
    # Try h1
    try:
        h1_elem = page.query_selector("h1")
        if h1_elem:
            store_name = h1_elem.inner_text().strip()
    except:
        pass
    
    # Try title
    if not store_name:
        try:
            title = page.title().strip()
            if title:
                # Clean up common patterns
                title = title.replace("Amazon.com:", "").strip()
                if " - " in title:
                    title = title.split(" - ")[0].strip()
                store_name = title
        except:
            pass
    
    # Fallback: extract from URL
    if not store_name:
        try:
            url = page.url
            match = re.search(r'/stores/([^/]+)', url)
            if match:
                store_name = match.group(1).replace('-', ' ').replace('+', ' ')
        except:
            pass
    
    return store_name or "Unknown Store"


def count_store_products(store_url: str, headless: bool = True) -> Dict[str, any]:
    """
    Count total number of products in a store by scanning all category pages.
    Returns dict with 'total_count', 'products' (list of product dicts), and 'high_review_products'.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {'total_count': 0, 'products': [], 'high_review_products': []}

    print("\nScanning store for products...")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(
            user_agent='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )

        # Anti-detection for store scanning
        page = context.new_page()
        page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)
        page.set_viewport_size({"width": 1920, "height": 1080})

        all_products = {}  # ASIN -> product info dict
        category_pages = set()

        try:
            # Step 1: Load main store page and find ALL category pages
            print("Loading store page...")

            # Add human-like delay before loading
            import random
            delay = random.randint(2000, 4000)
            page.wait_for_timeout(delay)

            page.goto(store_url, timeout=60000, wait_until='domcontentloaded')  # Increased to 60s
            page.wait_for_timeout(3000)

            # Scroll extensively to load all navigation/category links
            print("Detecting category pages...")
            for scroll_round in range(15):  # More scrolls to find all nav
                page.evaluate("window.scrollBy(0, window.innerHeight)")
                page.wait_for_timeout(600)

            html = page.content()

            # Extract brand name from store URL
            brand_match = re.search(r'/stores/([^/]+)', store_url)
            brand_name = brand_match.group(1) if brand_match else None

            # Add main store page
            category_pages.add(store_url)

            # Find ALL category/sub-pages in the store (multiple patterns)
            # Pattern 1: /stores/<brand>/page/<id>
            if brand_name:
                category_pattern1 = rf'/stores/{re.escape(brand_name)}/page/[A-Z0-9\-_]+'
                category_links1 = re.findall(category_pattern1, html, re.IGNORECASE)
                for link in category_links1:
                    clean_link = link.split('?')[0].split('#')[0]
                    full_url = f"https://www.amazon.com{clean_link}"
                    category_pages.add(full_url)

            # Pattern 2: /stores/page/<id> (pages without brand name)
            category_pattern2 = r'/stores/page/[A-Z0-9\-_]+'
            category_links2 = re.findall(category_pattern2, html, re.IGNORECASE)
            for link in category_links2:
                clean_link = link.split('?')[0].split('#')[0]
                full_url = f"https://www.amazon.com{clean_link}"
                # Only add if not already present
                if full_url not in category_pages:
                    category_pages.add(full_url)

            print(f"Found {len(category_pages)} category page(s).")
            if len(category_pages) > 1:
                print("  Category pages:")
                for cp in list(category_pages)[:5]:
                    print(f"    • {cp[:75]}...")
                if len(category_pages) > 5:
                    print(f"    ... and {len(category_pages) - 5} more")

            # Step 2: Scan each category page for products
            for idx, category_url in enumerate(category_pages, 1):
                if len(all_products) >= 50:
                    print(f"✅ Reached 50 product limit. Stopping scan.")
                    break

                try:
                    print(f"[{idx}/{len(category_pages)}] Scanning: {category_url[:70]}...")
                    page.goto(category_url, timeout=30000)
                    page.wait_for_timeout(2000)

                    # Aggressive scrolling to load ALL products (max 50 scrolls)
                    no_new_count = 0
                    for scroll in range(50):
                        if len(all_products) >= 50:
                            break

                        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                        page.wait_for_timeout(500)

                        html = page.content()

                        # Extract ALL ASINs from page
                        asins = re.findall(r'/dp/([A-Z0-9]{10})', html)
                        data_asins = re.findall(r'data-asin="([A-Z0-9]{10})"', html)

                        before = len(all_products)

                        # Add new ASINs
                        for asin in set(asins + data_asins):
                            if asin and asin not in all_products and len(all_products) < 50:
                                # Filter out common non-store ASINs
                                # Gift cards often have specific patterns
                                all_products[asin] = {
                                    'asin': asin,
                                    'title': None,
                                    'review_count': 0
                                }

                        after = len(all_products)

                        if after > before:
                            no_new_count = 0
                            if scroll % 10 == 0 or after >= 50:
                                print(f"  → Found {len(all_products)} unique products so far.")
                        else:
                            no_new_count += 1

                        # Stop if no new products for 5 scrolls
                        if no_new_count >= 8:
                            break

                except Exception as e:
                    print(f"  ✗ Error scanning category: {str(e)[:50]}")
                    continue

            # Step 3: Visit product pages to get details and verify they're store products
            print(f"\nExtracting details for {len(all_products)} products...")

            verified_products = {}
            for idx, asin in enumerate(list(all_products.keys())[:50], 1):
                try:
                    product_url = f"https://www.amazon.com/dp/{asin}"
                    page.goto(product_url, timeout=30000)  # Increased to 30s from 20s
                    page.wait_for_timeout(2000)  # Wait 2s for full load

                    # Get title
                    title = None
                    try:
                        title_elem = page.query_selector("#productTitle")
                        if title_elem:
                            title = title_elem.inner_text().strip()
                    except:
                        pass

                    # Skip if no title found
                    if not title:
                        print(f"  ⏭️  No title for ASIN {asin}, skipping...")
                        continue

                    # Filter out Amazon gift cards and unrelated products
                    title_lower = title.lower()
                    if 'gift card' in title_lower or 'amazon.com' in title_lower or 'balance reload' in title_lower:
                        print(f"  ✗ Skipping: {title[:50]} (not a store product)")
                        continue

                    # Get review count
                    review_count = 0
                    try:
                        review_elem = page.query_selector("#acrCustomerReviewText")
                        if review_elem:
                            review_text = review_elem.inner_text().strip()
                            match = re.search(r'([\d,]+)', review_text)
                            if match:
                                review_count = int(match.group(1).replace(',', ''))
                    except:
                        pass

                    verified_products[asin] = {
                        'asin': asin,
                        'title': title,
                        'review_count': review_count
                    }

                    if idx % 10 == 0:
                        print(f"  Processed {idx}/{len(all_products)} products...")

                except Exception as e:
                    # Better error logging for timeouts
                    error_str = str(e)
                    if 'Timeout' in error_str or 'timeout' in error_str:
                        print(f"  ⏱️  Timeout on ASIN {asin}, skipping...")
                    else:
                        print(f"  ✗ Error on {asin}: {error_str[:40]}")
                    continue

            browser.close()

            # Prepare results
            products_list = list(verified_products.values())
            high_review_products = [p for p in products_list if p['review_count'] > 5000]

            total_count = len(products_list)

            return {
                'total_count': total_count,
                'products': products_list,
                'high_review_products': high_review_products
            }

        except Exception as e:
            error_str = str(e)
            print(f"Error scanning store: {error_str[:100]}")

            # If timeout, suggest it might be rate limiting
            if 'Timeout' in error_str or 'timeout' in error_str:
                print("\n⚠️  Amazon is slow to respond. This could be:")
                print("   • Temporary rate limiting (try again in a few minutes)")
                print("   • Network issues")
                print("   • Amazon detecting automated requests")
                print("\n💡 TIP: Wait 2-3 minutes before trying again.")

            browser.close()
            return {'total_count': 0, 'products': [], 'high_review_products': []}


def extract_social_links(store_url: str, brand_name: str, headless: bool = True) -> Dict[str, any]:
    """
    Extract social media links and contact information using multi-source intelligence.
    
    Multi-Source Strategy (Priority Order):
    1. Google Maps Search (PRIMARY) - Fast, verified business info (phone, website, social)
    2. Instagram Search (SECONDARY) - Official brand account verification
    3. DuckDuckGo Website Search (TERTIARY) - Deep website scan for contact info
    4. Amazon Store Page (FALLBACK) - Last resort
    
    Returns dict with 'social', 'email', 'phone', 'website', 'address', 'social_verified' keys.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {'social': [], 'email': [], 'phone': [], 'website': None, 'address': None, 'social_verified': {}}
    
    print(f"\n🔍 Multi-Source Intelligence Search for '{brand_name}'...")
    social_links = {}  # Platform -> URL mapping
    emails = []
    phone_numbers = []
    brand_website = None
    business_address = None
    
    with sync_playwright() as p:
        # Anti-bot detection settings
        browser = p.chromium.launch(
            headless=headless,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
            ]
        )
        context = browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            viewport={'width': 1920, 'height': 1080},
            locale='en-US',
            timezone_id='America/New_York',
        )
        
        # Anti-detection script
        context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
            window.chrome = { runtime: {} };
        """)
        
        page = context.new_page()
        
        try:
            # ============================================================
            # METHOD 1: GOOGLE MAPS SEARCH (PRIMARY - Fastest & Most Reliable)
            # ============================================================
            print(f"\n📍 [1/3] Searching Google Maps for '{brand_name}'...")
            
            maps_search_query = f"{brand_name} business"
            maps_url = f"https://www.google.com/maps/search/{quote_plus(maps_search_query)}"
            
            try:
                page.goto(maps_url, timeout=20000, wait_until='domcontentloaded')
                time.sleep(random.uniform(2, 4))  # Human-like delay
                
                # Wait for results to load
                page.wait_for_timeout(3000)
                
                # Scroll to load results
                for _ in range(2):
                    page.evaluate("window.scrollBy(0, 500)")
                    page.wait_for_timeout(800)
                
                # Check if we have results
                page_text = page.evaluate("document.body.innerText").lower()
                brand_name_lower = brand_name.lower()
                
                # Look for the first matching result
                if brand_name_lower in page_text:
                    print(f"  ✓ Found Maps listing")
                    
                    # Click first result to see details
                    try:
                        # Try to click the first result
                        first_result = page.query_selector('a[href*="/maps/place/"]')
                        if first_result:
                            first_result.click()
                            page.wait_for_timeout(3000)
                            
                            # Extract phone number
                            phone_selectors = [
                                'button[data-item-id*="phone"]',
                                'button[aria-label*="Phone"]',
                                '[data-tooltip="Copy phone number"]',
                                'button[data-item-id*="tel"]'
                            ]
                            
                            for selector in phone_selectors:
                                try:
                                    phone_elem = page.query_selector(selector)
                                    if phone_elem:
                                        phone_text = phone_elem.get_attribute('aria-label') or phone_elem.inner_text()
                                        # Extract phone from text
                                        phone_match = re.search(r'[\+\(]?[\d\s\-\(\)]{10,}', phone_text)
                                        if phone_match and phone_match.group(0) not in phone_numbers:
                                            phone_numbers.append(phone_match.group(0).strip())
                                            print(f"  📱 Phone (Maps): {phone_match.group(0).strip()}")
                                            break
                                except:
                                    continue
                            
                            # Extract website
                            website_selectors = [
                                'a[data-item-id*="authority"]',
                                'a[aria-label*="Website"]',
                                'button[data-item-id*="authority"]'
                            ]
                            
                            for selector in website_selectors:
                                try:
                                    website_elem = page.query_selector(selector)
                                    if website_elem:
                                        website_href = website_elem.get_attribute('href')
                                        if website_href and website_href.startswith('http'):
                                            # Clean Google redirect
                                            if '/url?q=' in website_href:
                                                from urllib.parse import unquote, parse_qs, urlparse
                                                parsed = urlparse(website_href)
                                                query_params = parse_qs(parsed.query)
                                                if 'q' in query_params:
                                                    website_href = query_params['q'][0]
                                            
                                            if not brand_website and 'google.com' not in website_href and 'maps' not in website_href:
                                                brand_website = website_href
                                                print(f"  🌐 Website (Maps): {brand_website}")
                                                break
                                except:
                                    continue
                            
                            # Extract address
                            try:
                                address_elem = page.query_selector('button[data-item-id*="address"]')
                                if address_elem:
                                    business_address = address_elem.get_attribute('aria-label') or address_elem.inner_text()
                                    if business_address:
                                        business_address = business_address.replace('Address: ', '').strip()
                                        print(f"  📍 Address (Maps): {business_address[:50]}...")
                            except:
                                pass
                            
                            # Extract social links from Maps (sometimes in description)
                            try:
                                # Check overview/about section
                                page_html = page.content()
                                
                                # Look for social media links
                                social_patterns_maps = {
                                    'Instagram': [r'instagram\.com/([^/\s\"\'\)]+)'],
                                    'Facebook': [r'facebook\.com/([^/\s\"\'\)]+)'],
                                    'Twitter': [r'(?:twitter|x)\.com/([^/\s\"\'\)]+)'],
                                }
                                
                                for platform, patterns in social_patterns_maps.items():
                                    if platform not in social_links:
                                        for pattern in patterns:
                                            matches = re.findall(pattern, page_html, re.IGNORECASE)
                                            if matches:
                                                username = matches[0]
                                                if platform == 'Instagram':
                                                    social_links[platform] = f"https://www.instagram.com/{username}"
                                                elif platform == 'Facebook':
                                                    social_links[platform] = f"https://www.facebook.com/{username}"
                                                elif platform == 'Twitter':
                                                    social_links[platform] = f"https://twitter.com/{username}"
                                                print(f"  ✅ {platform} (Maps): @{username}")
                                                break
                            except:
                                pass
                    except Exception as e:
                        print(f"  ⚠️  Could not extract Maps details: {str(e)[:40]}")
                else:
                    print(f"  ✗ No Maps listing found")
                    
            except Exception as e:
                print(f"  ✗ Maps search failed: {str(e)[:50]}")
            
            # ============================================================
            # METHOD 2: INSTAGRAM SEARCH (SECONDARY - Quick Social Verification)
            # ============================================================
            if 'Instagram' not in social_links:
                print(f"\n📸 [2/3] Searching Instagram for '@{brand_name.lower().replace(' ', '')}'...")
                
                # Try common Instagram username patterns
                possible_usernames = [
                    brand_name.lower().replace(' ', ''),
                    brand_name.lower().replace(' ', '_'),
                    brand_name.lower().replace(' ', '.'),
                    brand_name.lower().replace(' ', '').replace('the', ''),
                ]
                
                for username in possible_usernames[:2]:  # Try first 2 patterns
                    try:
                        # Use Instagram's public profile page (no login required)
                        insta_url = f"https://www.instagram.com/{username}/"
                        
                        page.goto(insta_url, timeout=15000, wait_until='domcontentloaded')
                        time.sleep(random.uniform(2, 3))
                        
                        # Check if profile exists (not 404)
                        page_text = page.evaluate("document.body.innerText").lower()
                        
                        if 'page not found' not in page_text and 'sorry' not in page_text:
                            # Profile exists! Verify it matches brand
                            page_html = page.content().lower()
                            
                            # Check if brand name appears in profile
                            if brand_name.lower() in page_text[:500] or brand_name.lower() in page_html[:2000]:
                                social_links['Instagram'] = insta_url
                                print(f"  ✅ Instagram: @{username}")
                                
                                # Try to extract website from bio
                                try:
                                    # Look for external link in bio
                                    bio_link_match = re.search(r'https?://[^\s<>"]+', page_html)
                                    if bio_link_match and not brand_website:
                                        potential_website = bio_link_match.group(0)
                                        if 'instagram.com' not in potential_website and 'facebook.com' not in potential_website:
                                            brand_website = potential_website
                                            print(f"  🌐 Website (Instagram bio): {brand_website}")
                                except:
                                    pass
                                
                                break
                            else:
                                print(f"  ⚠️  @{username} exists but may not be official")
                        else:
                            print(f"  ✗ @{username} not found")
                            
                    except Exception as e:
                        print(f"  ✗ Instagram check failed: {str(e)[:40]}")
                        continue
            else:
                print(f"\n📸 [2/3] Instagram already found from Maps ✓")
            
            # ============================================================
            # METHOD 3: DUCKDUCKGO WEBSITE SEARCH (TERTIARY - Deep Contact Scan)
            # ============================================================
            print(f"\n🌐 [3/3] Deep website scan via DuckDuckGo...")
            
            # Skip if we already have website from Maps/Instagram
            if not brand_website:
                # Step 1: Search DuckDuckGo for brand's official website
                search_query = f"{brand_name} official website"
                search_url = f"https://duckduckgo.com/html/?q={quote_plus(search_query)}"
                
                print(f"  📡 Searching: '{search_query}'")
            page.goto(search_url, timeout=30000, wait_until='domcontentloaded')
            page.wait_for_timeout(2000)
            
            # Extract search result URLs
            result_urls = []
            result_links = page.query_selector_all('a.result__a')
            
            for link in result_links:
                try:
                    href = link.get_attribute('href')
                    if href and 'uddg=' in href:
                        from urllib.parse import unquote
                        match = re.search(r'uddg=([^&]+)', href)
                        if match:
                            actual_url = unquote(match.group(1))
                            if actual_url.startswith('http'):
                                clean_url = actual_url.split('?')[0].split('#')[0]
                                if clean_url not in result_urls:
                                    result_urls.append(clean_url)
                    elif href and href.startswith('http'):
                        clean_url = href.split('?')[0].split('#')[0]
                        if clean_url not in result_urls:
                            result_urls.append(clean_url)
                except:
                    pass
            
            # Filter out marketplace and unrelated domains
            exclude_domains = [
                'amazon.com', 'amazon.co', 'ebay.com', 'walmart.com', 'target.com',
                'aliexpress.com', 'alibaba.com', 'etsy.com',
                'google.com', 'youtube.com', 'facebook.com', 'instagram.com',
                'twitter.com', 'linkedin.com', 'pinterest.com', 'tiktok.com',
                'wikipedia.org', 'yelp.com', 'bbb.org'
            ]
            
            filtered_urls = []
            for url in result_urls:
                url_lower = url.lower()
                if not any(domain in url_lower for domain in exclude_domains):
                    if len(url) > 15:
                        filtered_urls.append(url)
            
            result_urls = filtered_urls[:15]  # Check top 15 results
            print(f"  📋 Found {len(result_urls)} potential websites")
            
            # Step 2: Find the EXACT brand website with strict verification
            brand_website = None
            brand_name_lower = brand_name.lower()
            brand_words = set(brand_name_lower.split())
            # Derive a core token from the brand name (e.g., 'eltamd' from 'EltaMD Skin Care')
            tokens = re.findall(r'[a-z0-9]+', brand_name_lower)
            brand_core = ''
            for t in tokens:
                if len(t) > 2:
                    brand_core = t
                    break
            if not brand_core and tokens:
                brand_core = tokens[0]
            
            # Prefer candidates whose domain contains the brand_core by moving them first
            if 'brand_core' in locals() and brand_core:
                prioritized = []
                others = []
                for u in result_urls:
                    try:
                        dm = re.search(r'https?://(?:www\.)?([^/]+)', u)
                        domain = dm.group(1) if dm else ''
                        if brand_core in domain.replace('-', '').replace('.', ''):
                            prioritized.append(u)
                        else:
                            others.append(u)
                    except:
                        others.append(u)
                if prioritized:
                    result_urls = prioritized + others

            for idx, url in enumerate(result_urls, 1):
                try:
                    print(f"  🌐 Checking [{idx}/{len(result_urls)}]: {url[:65]}...")
                    page.goto(url, timeout=15000, wait_until='domcontentloaded')
                    page.wait_for_timeout(2000)
                    
                    # Get page content
                    page_title = page.title().lower()
                    page_text = page.evaluate("document.body.innerText").lower()
                    page_url = page.url.lower()
                    page_html = page.content().lower()
                    
                    # EXACT brand matching score
                    match_score = 0
                    
                    # 1. Brand name in domain (highest priority)
                    domain_match = re.search(r'https?://(?:www\.)?([^/]+)', page_url)
                    if domain_match:
                        domain = domain_match.group(1)
                        # Check if brand name is in domain (exact or close)
                        if brand_name_lower.replace(' ', '') in domain.replace('-', '').replace('.', ''):
                            match_score += 50
                            print(f"    ✓ Brand in domain")
                        # If brand_core token is in the domain, treat as high confidence too
                        elif brand_core and brand_core in domain.replace('-', '').replace('.', ''):
                            match_score += 50
                            print(f"    ✓ Brand core in domain: {brand_core}")
                        # Check if all brand words are in domain
                        elif all(word in domain for word in brand_words if len(word) > 2):
                            match_score += 40
                            print(f"    ✓ Brand words in domain")
                    
                    # 2. Brand name in page title (high priority)
                    if brand_name_lower in page_title:
                        match_score += 30
                        print(f"    ✓ Brand in title")
                    elif brand_core and brand_core in page_title:
                        match_score += 15
                        print(f"    ✓ Brand core in title: {brand_core}")
                    
                    # 3. Brand mentions in first 1000 characters (homepage intro)
                    first_content = page_text[:1000]
                    brand_mentions_top = first_content.count(brand_name_lower)
                    if brand_mentions_top >= 2:
                        match_score += 20
                        print(f"    ✓ Brand mentioned {brand_mentions_top}x in intro")
                    else:
                        core_mentions = first_content.count(brand_core) if brand_core else 0
                        if core_mentions >= 2:
                            match_score += 15
                            print(f"    ✓ Brand core mentioned {core_mentions}x in intro")
                    
                    # 4. Official indicators
                    official_markers = [
                        'official site', 'official website', 'welcome to ' + brand_name_lower,
                        brand_name_lower + ' official', 'copyright ' + brand_name_lower,
                        '© ' + brand_name_lower
                    ]
                    for marker in official_markers:
                        if marker in page_text[:2000]:
                            match_score += 15
                            print(f"    ✓ Official marker: '{marker[:30]}'")
                            break
                    
                    # 5. Meta tags verification
                    og_title = re.search(r'og:title["\']?\s+content=["\']([^"\']+)', page_html)
                    if og_title and brand_name_lower in og_title.group(1).lower():
                        match_score += 10
                        print(f"    ✓ Brand in meta tags")
                    
                    # STRICT: Only accept if score is high enough (>=50 for high confidence)
                    if match_score >= 50:
                        brand_website = page.url  # Use actual URL (may redirect)
                        print(f"    ✅ VERIFIED! Match score: {match_score}")
                        print(f"    Official website: {brand_website}")
                        break
                    elif match_score >= 30:
                        print(f"    ⚠️  Possible match (score: {match_score}) - checking more...")
                    else:
                        print(f"    ❌ Not a match (score: {match_score})")
                        
                except Exception as e:
                    print(f"    ✗ Error: {str(e)[:40]}")
                    continue
            
            # Step 3: If we didn't verify a site, try a tolerant fallback: pick the best candidate
            if not brand_website:
                # Try to find a candidate that contains the brand_core in domain or title
                for url in result_urls:
                    try:
                        dm = re.search(r'https?://(?:www\.)?([^/]+)', url)
                        domain = dm.group(1) if dm else ''
                        if brand_core and brand_core in domain.replace('-', '').replace('.', ''):
                            brand_website = url
                            print(f"    ⚠️  Fallback: using candidate site (unverified) because core token found in domain: {brand_website}")
                            break
                    except:
                        continue
            # Step 3: Extract comprehensive contact information
            if brand_website:
                print(f"\n  📞 Extracting contact information from official website...")
                
                # Pages to check for contact info
                pages_to_check = [
                    brand_website,
                    f"{brand_website.rstrip('/')}/contact",
                    f"{brand_website.rstrip('/')}/contact-us",
                    f"{brand_website.rstrip('/')}/about",
                    f"{brand_website.rstrip('/')}/about-us",
                    f"{brand_website.rstrip('/')}/support",
                ]
                
                all_page_links = []
                
                for check_url in pages_to_check:
                    try:
                        print(f"  🔍 Checking: {check_url[:70]}...")
                        page.goto(check_url, timeout=30000)  # Increased from 12s to 30s
                        page.wait_for_timeout(2000)  # Increased from 1.5s to 2s
                        
                        # Scroll to load everything
                        for i in range(3):
                            page.evaluate("window.scrollBy(0, window.innerHeight)")
                            page.wait_for_timeout(400)
                        
                        # Get all links
                        link_elements = page.query_selector_all('a[href]')
                        for elem in link_elements:
                            try:
                                href = elem.get_attribute('href')
                                if href:
                                    all_page_links.append(href)
                            except:
                                pass
                        
                        # Get page text for email/phone extraction
                        page_text = page.evaluate("document.body.innerText")
                        page_html = page.content()
                        
                        # === EXTRACT BUSINESS EMAILS ===
                        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
                        found_emails = re.findall(email_pattern, page_text)
                        
                        # Prioritize business emails
                        priority_keywords = ['contact', 'support', 'info', 'hello', 'sales', 'service', 
                                           'help', 'inquiry', 'business', 'press', 'media']
                        
                        for email in found_emails:
                            email_lower = email.lower()
                            # Skip invalid/fake emails
                            if (email not in emails and '@' in email and 
                                not any(x in email_lower for x in ['.png', '.jpg', '.gif', 'example.com', 
                                                                    'test.com', 'domain.com', 'yoursite.com',
                                                                    'sentry.io', 'gstatic.com', 'schema.org'])):
                                
                                # Prioritize business emails
                                is_priority = any(keyword in email_lower for keyword in priority_keywords)
                                
                                if is_priority:
                                    emails.insert(0, email)  # Add to front
                                    print(f"    ✉️  Business Email: {email}")
                                else:
                                    emails.append(email)
                                    print(f"    📧 Email: {email}")
                        
                        # Check mailto links
                        mailto_links = re.findall(r'mailto:([^"\'?\s]+)', page_html, re.IGNORECASE)
                        for email in mailto_links:
                            email = email.strip()
                            if email and email not in emails and '@' in email:
                                emails.insert(0, email)
                                print(f"    ✉️  Email (mailto): {email}")
                        
                        # === EXTRACT PHONE NUMBERS ===
                        # Improved phone patterns - avoid random number sequences
                        phone_patterns = [
                            r'\+\d{1,3}[\s\-\.]?\(?\d{2,4}\)?[\s\-\.]?\d{3,4}[\s\-\.]?\d{4}',  # International: +1-800-123-4567
                            r'\b1[\s\-\.]?\(?\d{3}\)?[\s\-\.]?\d{3}[\s\-\.]?\d{4}\b',  # US toll-free: 1-800-123-4567
                            r'\(\d{3}\)[\s\-\.]?\d{3}[\s\-\.]?\d{4}',  # (800) 123-4567
                            r'\b\d{3}[\s\-\.]\d{3}[\s\-\.]\d{4}\b',  # 800-123-4567
                        ]
                        
                        for pattern in phone_patterns:
                            found_phones = re.findall(pattern, page_text)
                            for phone in found_phones:
                                # Clean and validate
                                clean_phone = re.sub(r'[^\d]', '', phone)
                                # Only accept if it looks like a real phone (10-15 digits, has separators)
                                if 10 <= len(clean_phone) <= 15 and phone not in phone_numbers:
                                    # Must have at least one separator (space, dash, dot, parenthesis)
                                    if any(sep in phone for sep in ['-', '.', ' ', '(', ')']):
                                        phone_numbers.append(phone.strip())
                                        print(f"    📱 Phone: {phone}")
                        
                    except Exception as e:
                        continue
                
                # === EXTRACT & VERIFY SOCIAL MEDIA LINKS ===
                print(f"\n  🔗 Extracting social media links...")
                
                # More flexible social patterns - match base domains too
                social_patterns = {
                    'Instagram': ['instagram.com/', 'instagr.am/'],
                    'LinkedIn': ['linkedin.com/'],  # Simplified - catches all LinkedIn URLs
                    'Twitter': ['twitter.com/', 'x.com/'],
                    'Facebook': ['facebook.com/', 'fb.com/', 'fb.me/'],
                    'YouTube': ['youtube.com/'],  # Simplified - catches all YouTube URLs
                    'TikTok': ['tiktok.com/'],  # Simplified
                    'Pinterest': ['pinterest.com/'],
                    'Snapchat': ['snapchat.com/'],
                }
                
                from urllib.parse import urljoin
                
                # Also search directly in page HTML for social links (more reliable)
                print(f"  📄 Scanning page HTML for social links...")
                # Scan all candidate pages for social links (not only first 3)
                for check_url in pages_to_check:
                    try:
                        page.goto(check_url, timeout=10000)
                        page.wait_for_timeout(1000)
                        page_html = page.content()
                        
                        # Direct regex search in HTML
                        for platform, patterns in social_patterns.items():
                            if platform not in social_links:
                                for pattern in patterns:
                                    # Find all matches in HTML
                                    regex_pattern = rf'https?://(?:www\.)?{re.escape(pattern)}([^"\'\s<>]+)'
                                    matches = re.findall(regex_pattern, page_html, re.IGNORECASE)
                                    
                                    for match in matches:
                                        full_link = f"https://{pattern}{match}"
                                        clean_link = full_link.split('?')[0].split('#')[0]
                                        
                                        # Skip non-profile pages
                                        if 'instagram.com' in clean_link:
                                            if any(x in clean_link for x in ['/accounts', '/login', '/explore', '/p/', '/reel/', '/direct']):
                                                continue
                                        elif 'facebook.com' in clean_link:
                                            if any(x in clean_link for x in ['/login', '/sharer', '/share.php', '/dialog']):
                                                continue
                                        elif 'twitter.com' in clean_link or 'x.com' in clean_link:
                                            if any(x in clean_link for x in ['/login', '/i/', '/intent', '/share']):
                                                continue
                                        elif 'linkedin.com' in clean_link:
                                            if any(x in clean_link for x in ['/login', '/signup', '/uas', '/authwall']):
                                                continue
                                        elif 'youtube.com' in clean_link:
                                            if any(x in clean_link for x in ['/watch', '/playlist', '/shorts', '/results']):
                                                continue
                                        
                                        # Validate username exists
                                        username = match.split('/')[0] if '/' in match else match
                                        if username and username not in ['home', 'about', 'privacy', 'terms', 'help', 'support']:
                                            social_links[platform] = clean_link
                                            handle = f"@{username}" if platform in ['Instagram', 'Twitter', 'TikTok'] else username
                                            print(f"    ✅ {platform}: {handle}")
                                            print(f"       {clean_link}")
                                            break
                    except:
                        continue

                # If we still haven't found some platforms, try a second pass
                missing_platforms = [p for p in social_patterns.keys() if p not in social_links]
                if missing_platforms:
                    print(f"  🔁 Retrying pages to catch JS-rendered social links for: {', '.join(missing_platforms)}")
                    for check_url in pages_to_check:
                        try:
                            # Try a full load and longer timeout for JS-heavy pages
                            page.goto(check_url, timeout=20000, wait_until='load')
                            page.wait_for_timeout(2000)
                            page_html = page.content()
                            for platform, patterns in social_patterns.items():
                                if platform in social_links:
                                    continue
                                for pattern in patterns:
                                    regex_pattern = rf'https?://(?:www\.)?{re.escape(pattern)}([^"\'\s<>]+)'
                                    matches = re.findall(regex_pattern, page_html, re.IGNORECASE)
                                    if matches:
                                        match = matches[0]
                                        full_link = f"https://{pattern}{match}"
                                        clean_link = full_link.split('?')[0].split('#')[0]
                                        # basic filter
                                        if any(x in clean_link for x in ['login', 'accounts', 'share', 'intent']):
                                            continue
                                        social_links[platform] = clean_link
                                        print(f"    ✅ (retry) {platform}: {clean_link}")
                                        break
                                
                        except:
                            continue
                
                # Original method - scan collected links
                for link in all_page_links:
                    link_lower = link.lower()
                    
                    for platform, patterns in social_patterns.items():
                        if platform in social_links:  # Skip if already found
                            continue
                            
                        for pattern in patterns:
                            if pattern in link_lower:
                                # Clean the link
                                clean_link = link.split('?')[0].split('#')[0].strip()
                                
                                # Skip non-profile pages
                                skip_paths = ['/login', '/signup', '/register', '/auth', '/oauth']
                                
                                # Platform-specific filtering
                                if 'instagram.com' in clean_link:
                                    if any(x in clean_link for x in ['/accounts', '/login', '/explore', '/p/', '/reel/', '/direct']):
                                        continue
                                elif 'facebook.com' in clean_link:
                                    if any(x in clean_link for x in ['/login', '/sharer', '/share.php', '/dialog']):
                                        continue
                                elif 'twitter.com' in clean_link or 'x.com' in clean_link:
                                    if any(x in clean_link for x in ['/login', '/i/', '/intent', '/share']):
                                        continue
                                elif 'linkedin.com' in clean_link:
                                    if any(x in clean_link for x in ['/login', '/signup', '/uas', '/authwall']):
                                        continue
                                elif 'youtube.com' in clean_link:
                                    if any(x in clean_link for x in ['/watch', '/playlist', '/shorts', '/results']):
                                        continue
                                
                                # Make absolute URL
                                if not clean_link.startswith('http'):
                                    clean_link = urljoin(brand_website, clean_link)
                                
                                # Verify it's a real social link
                                if clean_link.startswith('http'):
                                    # Extract username/handle for verification
                                    username_match = None
                                    
                                    if platform == 'Instagram':
                                        username_match = re.search(r'instagram\.com/([^/?]+)', clean_link)
                                    elif platform == 'Twitter':
                                        username_match = re.search(r'(?:twitter|x)\.com/([^/?]+)', clean_link)
                                    elif platform == 'LinkedIn':
                                        username_match = re.search(r'linkedin\.com/(?:company|in|showcase)/([^/?]+)', clean_link)
                                        if not username_match:
                                            username_match = re.search(r'linkedin\.com/([^/?]+)', clean_link)
                                    elif platform == 'Facebook':
                                        username_match = re.search(r'facebook\.com/([^/?]+)', clean_link)
                                    elif platform == 'TikTok':
                                        username_match = re.search(r'tiktok\.com/@?([^/?]+)', clean_link)
                                    elif platform == 'YouTube':
                                        username_match = re.search(r'youtube\.com/(?:c|user|@|channel)/([^/?]+)', clean_link)
                                        if not username_match:
                                            username_match = re.search(r'youtube\.com/([^/?]+)', clean_link)
                                    
                                    # Only add if not already present and looks valid
                                    if platform not in social_links:
                                        # Validate it's not a generic page
                                        if username_match and username_match.group(1):
                                            username = username_match.group(1)
                                            # Skip generic paths
                                            if username not in ['home', 'about', 'privacy', 'terms', 'help', 'support']:
                                                social_links[platform] = clean_link
                                                handle = f"@{username}" if platform in ['Instagram', 'Twitter', 'TikTok'] else username
                                                print(f"    ✅ {platform}: {handle}")
                                                print(f"       {clean_link}")
                                
                                break
                
                # If no social found on main pages, try footer links
                if len(social_links) < 3:  # Changed from 2 to 3 - be more aggressive
                    print(f"  🔍 Checking footer for social links...")
                    try:
                        page.goto(brand_website, timeout=30000)  # Increased from 12s to 30s
                        page.wait_for_timeout(2000)  # Increased from 1.5s to 2s
                        
                        # Check footer specifically
                        footer = page.query_selector('footer')
                        if footer:
                            footer_html = footer.inner_html()
                            footer_links = re.findall(r'href=["\']([^"\']+)["\']', footer_html)
                            
                            for link in footer_links:
                                link_lower = link.lower()
                                for platform, patterns in social_patterns.items():
                                    for pattern in patterns:
                                        if pattern in link_lower and platform not in social_links:
                                            clean_link = link.split('?')[0].split('#')[0]
                                            
                                            # Apply same filtering as above
                                            if 'instagram.com' in clean_link and any(x in clean_link for x in ['/accounts', '/login', '/explore', '/p/', '/reel/']):
                                                continue
                                            if 'facebook.com' in clean_link and any(x in clean_link for x in ['/login', '/sharer', '/share.php']):
                                                continue
                                            if ('twitter.com' in clean_link or 'x.com' in clean_link) and any(x in clean_link for x in ['/login', '/i/', '/intent']):
                                                continue
                                            if 'youtube.com' in clean_link and any(x in clean_link for x in ['/watch', '/playlist', '/shorts']):
                                                continue
                                            
                                            if not clean_link.startswith('http'):
                                                clean_link = urljoin(brand_website, clean_link)
                                            if clean_link.startswith('http'):
                                                social_links[platform] = clean_link
                                                print(f"    ✅ {platform} (footer): {clean_link}")
                                            break
                    except:
                        pass

                    # Site-specific aggressive footer and structured-data extraction
                    try:
                        domain_ok = False
                        try:
                            dm = re.search(r'https?://(?:www\.)?([^/]+)', brand_website)
                            domain = dm.group(1) if dm else ''
                            domain_ok = 'eltamd.com' in domain or ('brand_core' in locals() and brand_core == 'eltamd')
                        except:
                            domain_ok = False

                        if domain_ok:
                            print("  🔬 Running eltamd-specific footer extraction...")
                            # Re-load homepage just in case
                            page.goto(brand_website, timeout=20000, wait_until='load')
                            page.wait_for_timeout(2500)

                            # 1) Mailto links in footer
                            try:
                                footer = page.query_selector('footer')
                                if footer:
                                    fhtml = footer.inner_html()
                                    mails = re.findall(r'mailto:([^"\'>\s]+)', fhtml, re.IGNORECASE)
                                    for m in mails:
                                        if m and m not in emails:
                                            emails.insert(0, m)
                                            print(f"    ✉️  Footer mailto: {m}")
                            except:
                                pass

                            # 1b) Look for obfuscated emails (e.g. 'name [at] domain.com') in page text
                            try:
                                page_text = page.evaluate("document.body.innerText")
                                obf_matches = re.findall(r'([\w.%-]+)\s*(?:@|\[at\]|\(at\)|\s+at\s+)\s*([\w.-]+\.[A-Za-z]{2,})', page_text, re.IGNORECASE)
                                for a,b in obf_matches:
                                    candidate = f"{a}@{b}"
                                    if candidate and candidate not in emails:
                                        emails.insert(0, candidate)
                                        print(f"    ✉️  Obfuscated email found: {candidate}")
                            except:
                                pass

                            # 2) Footer anchors with aria-label / title or svg icons
                            try:
                                anchors = page.query_selector_all('footer a')
                                for a in anchors:
                                    try:
                                        href = a.get_attribute('href') or ''
                                        aria = (a.get_attribute('aria-label') or '').lower()
                                        title = (a.get_attribute('title') or '').lower()
                                        inner = a.inner_text().lower() or ''
                                        joined = ' '.join([aria, title, inner])
                                        if href:
                                            for platform, patterns in social_patterns.items():
                                                for pattern in patterns:
                                                    if pattern in href.lower() or pattern.replace('.','') in joined:
                                                        clean_link = href.split('?')[0].split('#')[0]
                                                        if not clean_link.startswith('http'):
                                                            clean_link = urljoin(brand_website, clean_link)
                                                        if platform not in social_links and clean_link.startswith('http'):
                                                            social_links[platform] = clean_link
                                                            print(f"    ✅ {platform} (eltamd-footer): {clean_link}")
                                    except:
                                        continue
                            except:
                                pass

                            # 2b) Look for contact forms on /contact pages and capture form action endpoints
                            try:
                                # Check contact page specifically
                                contact_url = brand_website.rstrip('/') + '/contact'
                                page.goto(contact_url, timeout=15000, wait_until='domcontentloaded')
                                page.wait_for_timeout(1200)
                                forms = page.query_selector_all('form')
                                for f in forms:
                                    try:
                                        action = f.get_attribute('action') or ''
                                        method = (f.get_attribute('method') or 'get').upper()
                                        if action:
                                            if not action.startswith('http'):
                                                action = urljoin(contact_url, action)
                                            print(f"    📝 Contact form found: action={action} method={method}")
                                    except:
                                        continue
                            except:
                                pass

                            # 3) Structured data (ld+json) search for emails/contacts
                            try:
                                scripts = page.query_selector_all('script[type="application/ld+json"]')
                                for s in scripts:
                                    try:
                                        text = s.inner_text()
                                        # find emails inside JSON-LD
                                        ms = re.findall(r'"email"\s*:\s*"([^"]+)"', text)
                                        for m in ms:
                                            if m and m not in emails:
                                                emails.insert(0, m)
                                                print(f"    ✉️  LD+JSON email: {m}")
                                    except:
                                        continue
                            except:
                                pass
                    except Exception:
                        pass
                
            else:
                print("  ❌ Could not verify official brand website")
                print("  📦 Checking Amazon store page as fallback...")
                
                # Fallback: Try Amazon store page
                try:
                    page.goto(store_url, timeout=30000)
                    page.wait_for_timeout(2000)
                    
                    for i in range(5):
                        page.evaluate("window.scrollBy(0, window.innerHeight)")
                        page.wait_for_timeout(500)
                    
                    all_links = page.query_selector_all('a[href]')
                    for elem in all_links:
                        try:
                            href = elem.get_attribute('href')
                            if href:
                                link_lower = href.lower()
                                
                                for platform, patterns in {'Instagram': ['instagram.com/'], 
                                                          'LinkedIn': ['linkedin.com/'],
                                                          'Twitter': ['twitter.com/', 'x.com/'],
                                                          'Facebook': ['facebook.com/']}.items():
                                    for pattern in patterns:
                                        if pattern in link_lower and 'amazon' not in link_lower:
                                            clean_link = href.split('?')[0].split('#')[0]
                                            if href.startswith('http') and platform not in social_links:
                                                social_links[platform] = clean_link
                                                print(f"    ✅ {platform} (Amazon): {clean_link}")
                                            break
                        except:
                            pass
                except:
                    pass
            
            browser.close()
            
        except Exception as e:
            print(f"  ❌ Error during extraction: {e}")
            browser.close()
    
    # Remove duplicates and clean up
    emails = list(dict.fromkeys(emails))  # Preserve order (business emails first)
    phone_numbers = list(dict.fromkeys(phone_numbers))
    
    # Convert social dict to list for backward compatibility
    social_list = list(social_links.values())
    
    # Summary of data sources used
    print(f"\n✅ Multi-Source Intelligence Complete!")
    print(f"  Sources used: Google Maps, Instagram, DuckDuckGo, Amazon")
    print(f"  Data collected: {len(social_links)} social links, {len(emails)} emails, {len(phone_numbers)} phones")
    
    return {
        'social': social_list,
        'social_verified': social_links,  # Platform -> URL mapping
        'email': emails,
        'phone': phone_numbers,
        'website': brand_website,
        'address': business_address
    }


def scrape_products_with_high_reviews(store_url: str, min_reviews: int = 5000, headless: bool = True) -> List[Dict[str, any]]:
    """
    Scrape products from store and return only those with reviews >= min_reviews.
    Returns list of dicts with 'title', 'review_count', and 'url'.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return []
    
    print(f"\nScraping products with >{min_reviews:,} reviews...")
    high_review_products = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(
            user_agent='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )

        page = context.new_page()
        page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)
        page.set_viewport_size({"width": 1920, "height": 1080})
        
        try:
            page.goto(store_url, timeout=60000, wait_until='domcontentloaded')  # Increased to 60s
            page.wait_for_timeout(2000)
            
            # Scroll to load products
            print("Scrolling to load products...")
            for i in range(30):
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                page.wait_for_timeout(600)
                
                if i % 10 == 0 and i > 0:
                    print(f"  Scrolled {i} times...")
            
            html = page.content()
            
            # Find all unique ASINs
            asins = re.findall(r'/dp/([A-Z0-9]{10})', html)
            data_asins = re.findall(r'data-asin="([A-Z0-9]{10})"', html)
            unique_asins = list(set(asins + data_asins))
            
            print(f"Found {len(unique_asins)} products. Checking review counts...")
            
            # Check each product
            for idx, asin in enumerate(unique_asins, 1):
                try:
                    product_url = f"https://www.amazon.com/dp/{asin}"
                    page.goto(product_url, timeout=30000)  # Increased from 12s to 30s
                    page.wait_for_timeout(2000)  # Increased from 800ms to 2s
                    
                    # Get title
                    title = None
                    try:
                        title_elem = page.query_selector("#productTitle")
                        if title_elem:
                            title = title_elem.inner_text().strip()
                    except:
                        pass
                    
                    # Get review count
                    review_count = 0
                    try:
                        review_elem = page.query_selector("#acrCustomerReviewText")
                        if review_elem:
                            review_text = review_elem.inner_text().strip()
                            match = re.search(r'([\d,]+)', review_text)
                            if match:
                                review_count = int(match.group(1).replace(',', ''))
                    except:
                        pass
                    
                    # Only add if reviews >= min_reviews
                    if review_count >= min_reviews and title:
                        high_review_products.append({
                            'title': title,
                            'review_count': review_count,
                            'url': product_url
                        })
                        print(f"  ✓ Found: {title[:60]}... ({review_count:,} reviews)")
                    
                    # Progress indicator
                    if idx % 10 == 0:
                        print(f"  Checked {idx}/{len(unique_asins)} products...")
                        
                except Exception:
                    continue
            
            browser.close()
            
        except Exception as e:
            print(f"Error scraping products: {e}")
            browser.close()
    
    return high_review_products


def main():
    print("\n" + "="*60)
    print("Amazon Store Finder")
    print("="*60)
    # Determine headless mode from CLI flag
    headless = not ('--headful' in sys.argv)

    # (remaining-store loop moved later in the flow)
    
    # Get keyword from user
    try:
        keyword = input("\nEnter brand/store keyword: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nExiting.")
        sys.exit(0)
    
    if not keyword:
        print("No keyword entered. Exiting.")
        sys.exit(0)
    
    # Find stores
    stores = find_stores(keyword, headless=headless)
    
    # Display results
    print("\n" + "="*60)
    if not stores:
        print(f"No stores found matching '{keyword}'.")
        print("="*60)
        return
    
    print(f"Found {len(stores)} store(s) matching '{keyword}':")
    print("="*60 + "\n")
    
    for idx, store in enumerate(stores, 1):
        print(f"{idx}. {store['name']}")
        print(f"   URL: {store['url']}\n")
    
    # Ask user to select a store
    print("="*60)
    while True:
        try:
            choice = input(f"\nSelect a store (1-{len(stores)}) or 'q' to quit: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            return
        
        if choice.lower() == 'q':
            print("Exiting.")
            return
        
        if choice.isdigit():
            idx = int(choice)
            if 1 <= idx <= len(stores):
                selected_store = stores[idx - 1]
                break
        
        print("Invalid choice. Please try again.")
    
    # Display selected store details
    print("\n" + "="*60)
    print("SELECTED STORE DETAILS")
    print("="*60)
    print(f"Store Name: {selected_store['name']}")
    print(f"Store URL: {selected_store['url']}")
    print("="*60)
    
    # Scan store and collect products (up to 50)
    store_data = count_store_products(selected_store['url'], headless=headless)
    
    print("\n" + "="*60)
    print("PRODUCT COUNT")
    print("="*60)
    if store_data['total_count'] >= 50:
        print(f"✅ Store has 50+ products (limit reached).")
        print(f"   Verified: {store_data['total_count']} products")
    elif store_data['total_count'] > 0:
        print(f"Total Products: {store_data['total_count']}")
    else:
        print("Could not determine product count.")
    print("="*60)
    
    # Extract social links (pass brand name for better search)
    social_data = extract_social_links(selected_store['url'], selected_store['name'], headless=headless)
    
    # SUMMARY
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    print(f"Store: {selected_store['name']}")
    print(f"Total Products Scanned: {store_data['total_count']}")
    print(f"Products with >5,000 Reviews: {len(store_data['high_review_products'])}")
    print("="*60)
    
    # SOCIAL LINKS & CONTACT INFORMATION
    print("\n" + "="*60)
    print("📞 CONTACT INFORMATION")
    print("="*60)
    
    # Show official website if found
    if social_data.get('website'):
        print(f"\n🌐 Official Website:")
        print(f"   {social_data['website']}")
    else:
        print(f"\n🌐 Official Website: Not found")
    
    # Business address
    if social_data.get('address'):
        print(f"\n📍 Business Address:")
        print(f"   {social_data['address']}")
    
    # Business emails (prioritized)
    if social_data.get('email'):
        print(f"\n✉️  Email Addresses ({len(social_data['email'])} found):")
        for idx, email in enumerate(social_data['email'], 1):
            # Mark business/priority emails
            email_lower = email.lower()
            if any(x in email_lower for x in ['contact', 'support', 'info', 'hello', 'sales', 'service']):
                print(f"   {idx}. {email} ⭐ (Business)")
            else:
                print(f"   {idx}. {email}")
    else:
        print(f"\n✉️  Email Addresses: None found")
    
    # Phone numbers
    if social_data.get('phone'):
        print(f"\n📱 Phone Numbers ({len(social_data['phone'])} found):")
        for idx, phone in enumerate(social_data['phone'], 1):
            print(f"   {idx}. {phone}")
    else:
        print(f"\n📱 Phone Numbers: None found")
    
    # Social media (verified with platform names)
    print(f"\n🔗 Social Media Links:")
    if social_data.get('social_verified'):
        # Show verified social accounts with platform names
        for platform, link in social_data['social_verified'].items():
            # Extract username/handle
            username = "Account"
            if 'instagram.com/' in link:
                match = re.search(r'instagram\.com/([^/?]+)', link)
                username = f"@{match.group(1)}" if match else "Account"
            elif 'twitter.com/' in link or 'x.com/' in link:
                match = re.search(r'(?:twitter|x)\.com/([^/?]+)', link)
                username = f"@{match.group(1)}" if match else "Account"
            elif 'linkedin.com/' in link:
                match = re.search(r'linkedin\.com/(?:company|in)/([^/?]+)', link)
                username = match.group(1) if match else "Account"
            elif 'tiktok.com/@' in link:
                match = re.search(r'tiktok\.com/@([^/?]+)', link)
                username = f"@{match.group(1)}" if match else "Account"
            
            print(f"   • {platform:12} {username:20} {link}")
    elif social_data.get('social'):
        # Fallback to list format
        for link in social_data['social']:
            print(f"   • {link}")
    else:
        print(f"   None found")
    
    print("="*60)
    
    # HIGH REVIEW PRODUCTS
    print("\n" + "="*60)
    print(f"🧾 PRODUCTS WITH MORE THAN 5,000 REVIEWS")
    print("="*60)
    if store_data['high_review_products']:
        print(f"Found {len(store_data['high_review_products'])} product(s):\n")
        
        # Sort by review count (highest first)
        store_data['high_review_products'].sort(key=lambda x: x['review_count'], reverse=True)
        
        for idx, product in enumerate(store_data['high_review_products'], 1):
            title = product['title'] if product['title'] else f"Product {product['asin']}"
            print(f"{idx}. {title}")
            print(f"   ASIN: {product['asin']}")
            print(f"   Reviews: {product['review_count']:,}")
            print(f"   URL: https://www.amazon.com/dp/{product['asin']}\n")
    else:
        print("No products found with more than 5,000 reviews.")
    print("="*60)

    # After processing the selected store, offer to process remaining stores (if any)
    try:
        remaining = [s for s in stores if s != selected_store]
        if remaining:
            while remaining:
                print("\nRemaining store options:")
                for i, s in enumerate(remaining, 1):
                    print(f"  {i}. {s['name']}   {s['url']}")

                try:
                    nxt = input("\nEnter number to process next store, 's' to skip remaining, or 'q' to quit: ").strip()
                except (EOFError, KeyboardInterrupt):
                    print("\nExiting remaining-store loop.")
                    break

                if nxt.lower() == 'q':
                    print("Exiting.")
                    sys.exit(0)
                if nxt.lower() == 's':
                    print("Skipping remaining stores.")
                    break

                if nxt.isdigit():
                    sel_idx = int(nxt)
                    if 1 <= sel_idx <= len(remaining):
                        next_store = remaining.pop(sel_idx - 1)

                        print("\n" + "="*60)
                        print("PROCESSING ADDITIONAL STORE")
                        print("="*60)
                        print(f"Store Name: {next_store['name']}")
                        print(f"Store URL: {next_store['url']}")
                        print("="*60)

                        next_store_data = count_store_products(next_store['url'], headless=headless)
                        next_social = extract_social_links(next_store['url'], next_store['name'], headless=headless)

                        print("\n" + "="*60)
                        print(f"SUMMARY for {next_store['name']}")
                        print("="*60)
                        print(f"Total Products Scanned: {next_store_data['total_count']}")
                        print(f"Products with >5,000 Reviews: {len(next_store_data['high_review_products'])}")
                        print("="*60)

                        if next_social.get('website'):
                            print(f"\n🌐 Official Website: {next_social['website']}")
                        if next_social.get('email'):
                            print(f"\n✉️  Emails: {', '.join(next_social['email'])}")
                        if next_social.get('phone'):
                            print(f"\n📱 Phones: {', '.join(next_social['phone'])}")
                        if next_social.get('social_verified'):
                            print(f"\n🔗 Social: {', '.join([f'{k}: {v}' for k,v in next_social['social_verified'].items()])}")
                        elif next_social.get('social'):
                            print(f"\n🔗 Social (unverified): {', '.join(next_social['social'])}")
                        print("="*60)
                        continue
                    else:
                        print("Invalid selection. Please choose a valid number.")
                        continue
                else:
                    print("Invalid input. Enter a number, 's' or 'q'.")
                    continue
    except Exception:
        pass


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user. Exiting.")
        sys.exit(0)
    except Exception as e:
        print(f"\nAn unexpected error occurred: {e}")
        sys.exit(1)
