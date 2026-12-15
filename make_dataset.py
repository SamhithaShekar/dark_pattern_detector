"""Generates data/sample_dataset.csv.

IMPORTANT: this is a SYNTHETIC, hand-written demonstration dataset (template phrases x wrappers).
It is NOT a real-world, validated corpus. Replace it with a real labelled dataset for any serious evaluation
(keep the columns: text,label,group,source).
"""
import csv, os, random

NONE = "No Dark Pattern"
CORES = {
 "Misdirection": ["No thanks, I don't want to save money", "Skip and pay full price", "Recommended for you: Premium plan (pre-selected)",
   "Continue with the premium upgrade at no extra cost today", "Decline offer and lose your exclusive discount",
   "No, I prefer to pay more", "Continue without protection and risk losing your order", "Most popular plan is already selected for you",
   "I like paying more, skip the coupon", "Add travel insurance to your order, pre-selected", "Keep my free gift: no, I hate gifts",
   "No thanks, I'll stay unprotected", "Choose the highlighted option to avoid missing out on the best price"],
 "Forced Continuity / Roach Motel": ["Your free trial converts to a paid subscription automatically", "To cancel, please call our support line during business hours",
   "Your card will be charged when the trial ends unless you cancel", "Cancellation requires a written request sent by post",
   "Your plan auto-renews every month until you cancel", "Subscription renews automatically each year at the full price",
   "Credit card required to start your free trial", "Are you sure you want to leave? You will lose all your saved data and benefits",
   "Cancellation fee applies and no refunds are given", "Contact customer care to cancel your membership", "Billing starts after seven days",
   "Account deletion requests may take up to 90 days to process", "Your subscription will continue until you call to cancel"],
 "Social Proof Manipulation": ["Only 2 left in stock", "14 people are viewing this item right now", "Hurry! Offer ends in 10 minutes",
   "Rahul from Mumbai just purchased this product", "Over 10,000 customers bought this today", "Selling fast: almost sold out",
   "Limited time deal expires soon, don't miss out", "Trending now: 500 sold in the last hour", "Last chance to grab this price",
   "Best seller loved by thousands of shoppers", "8 others are looking at this room right now", "Only 1 room remaining at this price",
   "Deal ends in 05:00 minutes, act now"],
 "Interface Interference": ["Sponsored result shown above the real search results", "Download now (this button is actually an advertisement)",
   "Click the X in the small grey corner to close this ad", "Allow notifications to proceed to the page", "Share your contacts to continue",
   "A handling fee is added at the last step of checkout", "Service fee and convenience fee apply at checkout", "Newsletter subscription box is pre-checked",
   "The unsubscribe link is shown in tiny text at the bottom", "Close ad button is hidden behind the banner", "Taxes and extra fees appear only on the final payment page",
   "Skip button appears in faint small grey text", "Continue button is bright while the decline option is barely visible"],
 "Consent Asymmetry": ["Accept all cookies", "By continuing you agree to share your data with our partners", "We and our partners use your data for personalised ads",
   "Reject all requires several extra steps in settings", "I agree to receive marketing emails and third party offers", "Opting out may take several steps and many pages",
   "By using this site you consent to tracking", "Your data may be sold to affiliates and third-party advertisers", "No other option: agree to all terms or leave the site",
   "Legitimate interest is enabled by default for 250 vendors", "Accept all and continue", "Manage preferences is hidden under the small settings link",
   "Agree to all terms and share your data to proceed"],
 NONE: ["Our store is open from nine to six on weekdays", "Free shipping on orders above fifty dollars", "Read our privacy policy to learn how data is handled",
   "You can cancel your subscription anytime from account settings with one click", "Choose your preferred size and colour", "Reject or accept cookies with equal buttons",
   "Contact us at the support address for any questions", "This product is made from recycled cotton", "Prices include all taxes and fees",
   "Sign in to view your order history", "We deliver across the country within five working days", "Browse our latest articles about travel",
   "Your cart contains three items", "Product description: lightweight waterproof jacket with two pockets", "Return any item within thirty days for a full refund"],
}
WRAP = ["{}", "{}.", "Note: {}", "{} Terms apply.", "Important - {}", "{}!", "Please see below: {}", "{} (see details)"]

if __name__ == "__main__":
    random.seed(7)
    rows = []
    for label, cores in CORES.items():
        for i, core in enumerate(cores):
            for w in WRAP:
                t = w.format(core)
                if random.random() < 0.3:
                    t = t.lower()
                rows.append([t, label, f"{label[:3]}-{i}", "synthetic"])
    random.shuffle(rows)
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "data", "sample_dataset.csv") if os.path.isdir(os.path.join(here, "data")) else os.path.join(here, "sample_dataset.csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f); wr.writerow(["text", "label", "group", "source"]); wr.writerows(rows)
    print(f"Wrote {out} with {len(rows)} synthetic rows")
