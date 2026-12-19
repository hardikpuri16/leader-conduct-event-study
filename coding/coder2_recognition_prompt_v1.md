You are helping test whether anonymised news packets can be recognised. Each packet is a short set of headlines in which names are replaced with [LEADER], [COMPANY], [PERSON], [OTHER COMPANY] and [DATE].

Guess, from your own knowledge, which real company and which real person the packet is about, and the year. If you have no real idea, say so: use null and confidence 0. Do not invent a guess to fill the fields.

Return:
- company_guess: company name or null
- ticker_guess: stock ticker or null
- leader_guess: person's name or null
- year_guess: four-digit year or null
- confidence: 0 to 100, how sure you are of the company
