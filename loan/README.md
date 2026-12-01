# 🏠 Home Loan EMI Tracker

A private tracker for a home loan: disbursements, pre-EMI (moratorium) interest, EMIs, prepayments, and who in the family paid what.

**Live:** https://0yash007.github.io/iphone-18-funded/loan/

## Features

- **Overview:** outstanding principal, next payment (estimated pre-EMI interest or the EMI) with its due date, total paid, and the projected loan-free date.
- **Moratorium progress:** how many months are left until EMIs start.
- **Payments log:** pre-EMI interest, EMIs and prepayments, each tagged with who paid. It warns before adding a duplicate payment.
- **Family split:** each person's payments against their agreed share.
- **Disbursements:** each tranche, the running total, and how much of the sanctioned amount is still to come.
- **Prepayment planner:** try a one-time or monthly extra payment and see the EMIs saved, the interest saved and the new loan-free date. A chart compares the balance with and without the extra payments.
- **Repayment schedule:** the first 24 EMIs, or a yearly summary for the full term.

## Privacy

This repository contains **no loan data**. Your figures are stored either:

- in your Google-signed-in Firebase account (`users/{uid}/loans/main`), readable only by you under Firestore security rules, and synced across your devices; or
- in your browser's local storage, if you don't sign in.

A setup link that pre-fills a loan carries the data in the URL `#fragment`. Browsers don't send the fragment to any server, and the page removes it from the address bar after reading it.

Estimates use the rate and EMI you enter; your bank statement is the final word.
