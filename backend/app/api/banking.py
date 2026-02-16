
"""
Banking Sync Mock Layer for PrescriptoAI
Handles: Multi-account management, balance sync, transaction history, simulation

"You're not connecting a bank. 
You're connecting the financial blood of the business to the inventory brain."
"""

import random
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from fastapi import HTTPException
from backend.app.db.database import SessionLocal
# from backend.app.db.models import User, BankAccount, BankTransaction, UserPlan # Moved inside


# ============================================
# ACCOUNT MANAGEMENT
# ============================================

def get_user_accounts(user_id: int) -> List[Dict]:
    """Get all bank accounts for a user."""
    from backend.app.db.models import BankAccount
    db = SessionLocal()
    try:
        accounts = db.query(BankAccount).filter(
            BankAccount.user_id == user_id,
            BankAccount.is_active == True
        ).order_by(BankAccount.is_primary.desc()).all()
        
        return [{
            "id": acc.id,
            "name": acc.name,
            "provider": acc.provider,
            "account_type": acc.account_type,
            "balance": acc.balance,
            "currency": acc.currency,
            "is_primary": acc.is_primary,
            "institution_name": acc.institution_name,
            "last_sync": acc.last_sync.isoformat() if acc.last_sync else None,
            "sync_status": acc.sync_status,
            "created_at": acc.created_at.isoformat() if acc.created_at else None
        } for acc in accounts]
        
    finally:
        db.close()


def create_account(user_id: int, data: Dict) -> Dict:
    """
    Create a new bank account.
    If first account, automatically set as primary.
    """
    from backend.app.db.models import BankAccount
    db = SessionLocal()
    try:
        # Check existing accounts
        existing = db.query(BankAccount).filter(
            BankAccount.user_id == user_id,
            BankAccount.is_active == True
        ).count()
        
        account = BankAccount(
            user_id=user_id,
            name=data.get("name", "Bank Account"),
            provider=data.get("provider", "manual"),
            account_type=data.get("account_type", "checking"),
            balance=float(data.get("balance", 0)),
            currency=data.get("currency", "EUR"),
            is_primary=existing == 0,  # First account is primary
            institution_name=data.get("institution_name"),
            last_sync=datetime.utcnow() if data.get("provider") != "manual" else None
        )
        
        db.add(account)
        db.commit()
        db.refresh(account)
        
        return {
            "id": account.id,
            "name": account.name,
            "balance": account.balance,
            "is_primary": account.is_primary,
            "message": "Account created successfully"
        }
        
    finally:
        db.close()


def update_account(user_id: int, account_id: int, data: Dict) -> Dict:
    """Update bank account details."""
    from backend.app.db.models import BankAccount
    db = SessionLocal()
    try:
        account = db.query(BankAccount).filter(
            BankAccount.id == account_id,
            BankAccount.user_id == user_id
        ).first()
        
        if not account:
            raise HTTPException(status_code=404, detail="Account not found")
        
        if "name" in data:
            account.name = data["name"]
        if "balance" in data:
            account.balance = float(data["balance"])
        if "is_primary" in data and data["is_primary"]:
            # Unset other primaries
            db.query(BankAccount).filter(
                BankAccount.user_id == user_id,
                BankAccount.id != account_id
            ).update({"is_primary": False})
            account.is_primary = True
            
        account.updated_at = datetime.utcnow()
        db.commit()
        
        return {"success": True, "message": "Account updated"}
        
    finally:
        db.close()


def delete_account(user_id: int, account_id: int) -> Dict:
    """Delete (deactivate) a bank account."""
    from backend.app.db.models import BankAccount
    db = SessionLocal()
    try:
        account = db.query(BankAccount).filter(
            BankAccount.id == account_id,
            BankAccount.user_id == user_id
        ).first()
        
        if not account:
            raise HTTPException(status_code=404, detail="Account not found")
        
        account.is_active = False
        db.commit()
        
        # If was primary, assign new primary
        if account.is_primary:
            first_remaining = db.query(BankAccount).filter(
                BankAccount.user_id == user_id,
                BankAccount.is_active == True
            ).first()
            if first_remaining:
                first_remaining.is_primary = True
                db.commit()
        
        return {"success": True, "message": "Account deleted"}
        
    finally:
        db.close()


# ============================================
# BALANCE AGGREGATION
# ============================================

def get_total_balance(user_id: int) -> Dict:
    """
    Get aggregated balance across all accounts.
    This replaces manual bank_balance input in cashflow.
    """
    from backend.app.db.models import BankAccount
    db = SessionLocal()
    try:
        accounts = db.query(BankAccount).filter(
            BankAccount.user_id == user_id,
            BankAccount.is_active == True
        ).all()
        
        if not accounts:
            return {
                "total_balance": 0,
                "account_count": 0,
                "has_accounts": False,
                "primary_balance": 0,
                "breakdown": []
            }
        
        total = sum(acc.balance for acc in accounts)
        primary = next((acc for acc in accounts if acc.is_primary), accounts[0])
        
        return {
            "total_balance": total,
            "account_count": len(accounts),
            "has_accounts": True,
            "primary_balance": primary.balance,
            "currency": primary.currency,
            "breakdown": [
                {
                    "id": acc.id,
                    "name": acc.name,
                    "balance": acc.balance,
                    "provider": acc.provider
                }
                for acc in accounts
            ]
        }
        
    finally:
        db.close()


# ============================================
# TRANSACTIONS
# ============================================

def get_transactions(user_id: int, account_id: int = None, days: int = 30) -> List[Dict]:
    """Get recent transactions, optionally filtered by account."""
    from backend.app.db.models import BankAccount, BankTransaction
    db = SessionLocal()
    try:
        # Get user's account IDs
        account_query = db.query(BankAccount.id).filter(
            BankAccount.user_id == user_id,
            BankAccount.is_active == True
        )
        
        if account_id:
            account_query = account_query.filter(BankAccount.id == account_id)
        
        account_ids = [a.id for a in account_query.all()]
        
        if not account_ids:
            return []
        
        # Get transactions
        cutoff = datetime.utcnow() - timedelta(days=days)
        transactions = db.query(BankTransaction).filter(
            BankTransaction.bank_account_id.in_(account_ids),
            BankTransaction.date >= cutoff
        ).order_by(BankTransaction.date.desc()).limit(100).all()
        
        return [{
            "id": t.id,
            "account_id": t.bank_account_id,
            "amount": t.amount,
            "type": t.type,
            "description": t.description,
            "category": t.category,
            "date": t.date.isoformat() if t.date else None,
            "is_simulated": t.is_simulated
        } for t in transactions]
        
    finally:
        db.close()


def add_transaction(account_id: int, amount: float, tx_type: str, 
                    description: str = None, category: str = None,
                    is_simulated: bool = False) -> Dict:
    """Add a transaction and update account balance."""
    from backend.app.db.models import BankAccount, BankTransaction
    db = SessionLocal()
    try:
        account = db.query(BankAccount).filter(BankAccount.id == account_id).first()
        if not account:
            raise HTTPException(status_code=404, detail="Account not found")
        
        transaction = BankTransaction(
            bank_account_id=account_id,
            amount=abs(amount),
            type=tx_type,
            description=description,
            category=category,
            date=datetime.utcnow(),
            is_simulated=is_simulated
        )
        
        # Update balance
        if tx_type == "credit":
            account.balance += abs(amount)
        else:  # debit
            account.balance -= abs(amount)
        
        account.last_sync = datetime.utcnow()
        
        db.add(transaction)
        db.commit()
        
        return {
            "transaction_id": transaction.id,
            "new_balance": account.balance
        }
        
    finally:
        db.close()


# ============================================
# SIMULATION (Mock Banking)
# ============================================

MOCK_TRANSACTIONS = [
    {"type": "credit", "category": "sales", "descriptions": [
        "Shopify Payout", "WooCommerce Payment", "Amazon Settlement",
        "Customer Payment - Invoice #1234", "Online Store Revenue"
    ]},
    {"type": "debit", "category": "supplies", "descriptions": [
        "Supplier Payment - Inventory", "Wholesale Order #5678",
        "Product Restock", "Manufacturing Materials"
    ]},
    {"type": "debit", "category": "payroll", "descriptions": [
        "Monthly Payroll", "Employee Bonus", "Contractor Payment"
    ]},
    {"type": "debit", "category": "operations", "descriptions": [
        "Rent Payment", "Utilities Bill", "Software Subscription",
        "Insurance Premium", "Marketing Spend"
    ]}
]


def simulate_bank_sync(user_id: int) -> Dict:
    """
    Simulate a bank sync for testing.
    Adds random transactions and updates balances.
    """
    from backend.app.db.models import BankAccount, BankTransaction
    db = SessionLocal()
    try:
        accounts = db.query(BankAccount).filter(
            BankAccount.user_id == user_id,
            BankAccount.is_active == True
        ).all()
        
        if not accounts:
            raise HTTPException(status_code=400, detail="No accounts to sync")
        
        transactions_added = []
        
        for account in accounts:
            # Add 2-5 random transactions per account
            num_transactions = random.randint(2, 5)
            
            for _ in range(num_transactions):
                mock = random.choice(MOCK_TRANSACTIONS)
                
                # Generate realistic amounts
                if mock["type"] == "credit" and mock["category"] == "sales":
                    amount = random.uniform(500, 5000)
                elif mock["category"] == "payroll":
                    amount = random.uniform(2000, 8000)
                elif mock["category"] == "operations":
                    amount = random.uniform(100, 2000)
                else:
                    amount = random.uniform(200, 3000)
                
                amount = round(amount, 2)
                description = random.choice(mock["descriptions"])
                
                transaction = BankTransaction(
                    bank_account_id=account.id,
                    amount=amount,
                    type=mock["type"],
                    description=description,
                    category=mock["category"],
                    date=datetime.utcnow() - timedelta(hours=random.randint(1, 72)),
                    is_simulated=True
                )
                
                # Update balance
                if mock["type"] == "credit":
                    account.balance += amount
                else:
                    account.balance -= amount
                
                db.add(transaction)
                transactions_added.append({
                    "account": account.name,
                    "type": mock["type"],
                    "amount": amount,
                    "description": description
                })
            
            account.last_sync = datetime.utcnow()
            account.sync_status = "ok"
        
        db.commit()
        
        # Get new totals
        total = sum(acc.balance for acc in accounts)
        
        return {
            "success": True,
            "accounts_synced": len(accounts),
            "transactions_added": len(transactions_added),
            "new_total_balance": round(total, 2),
            "transactions": transactions_added
        }
        
    finally:
        db.close()


# ============================================
# CASHFLOW INTEGRATION
# ============================================

def get_bank_balance_for_cashflow(user_id: int) -> Optional[float]:
    """
    Get bank balance for cashflow calculations.
    Returns None if no accounts (fallback to manual input).
    """
    result = get_total_balance(user_id)
    
    if not result["has_accounts"]:
        return None
    
    return result["total_balance"]


def has_banking_connected(user_id: int) -> bool:
    """Check if user has any active bank accounts."""
    from backend.app.db.models import BankAccount
    db = SessionLocal()
    try:
        count = db.query(BankAccount).filter(
            BankAccount.user_id == user_id,
            BankAccount.is_active == True
        ).count()
        return count > 0
    finally:
        db.close()
