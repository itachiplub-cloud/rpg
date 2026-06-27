import random
from datetime import datetime, timedelta
from typing import Optional
from app.config import Config
from app.models.shop import ShopModel, ShopItem, PurchaseLog
from app.repositories.shop_repo import ShopRepository
from app.repositories.user_repo import UserRepository
from app.repositories.item_repo import ItemRepository
from app.services.economy import EconomyService


class ShopService:
    def __init__(self):
        self.shop_repo = ShopRepository()
        self.user_repo = UserRepository()
        self.item_repo = ItemRepository()
        self.economy = EconomyService()

    async def get_shop(self, shop_id: str = "main") -> Optional[ShopModel]:
        shop = await self.shop_repo.get_shop(shop_id)
        if not shop:
            shop = await self._create_default_shop(shop_id)
        return shop

    async def _create_default_shop(self, shop_id: str) -> ShopModel:
        item_ids = [
            "ITM000001", "ITM000002", "ITM000003",
            "ITM000004", "ITM000005", "ITM000006",
            "ITM000007", "ITM000008",
        ]
        items = []
        for item_id in item_ids:
            item = await self.item_repo.get_item(item_id)
            if item:
                items.append(ShopItem(
                    item_id=item.item_id,
                    name=item.name,
                    description=item.description,
                    type=item.type,
                    rarity=item.rarity,
                    price_amount=item.buy_price,
                ))

        shop = ShopModel(shop_id=shop_id, items=items)
        await self.shop_repo.create_shop(shop)
        return shop

    async def buy_item(self, user_id: int, item_id: str, quantity: int = 1) -> dict:
        shop = await self.get_shop()
        if not shop:
            return {"success": False, "message": "Shop unavailable"}

        shop_item = None
        for si in shop.items:
            if si.item_id == item_id:
                shop_item = si
                break

        if not shop_item:
            return {"success": False, "message": "Item not found in shop"}

        if shop_item.stock != -1 and shop_item.stock < quantity:
            return {"success": False, "message": "Not enough stock" }

        user = await self.user_repo.get(user_id)
        if not user:
            return {"success": False, "message": "User not found"}

        if user.level < shop_item.level_required:
            return {"success": False, "message": f"Level {shop_item.level_required} required"}

        total_price = int(shop_item.price_amount * quantity * (1 - shop_item.discount))

        balance = await self.economy.get_balance(user_id)
        if balance.get(shop_item.price_currency, 0) < total_price:
            return {"success": False, "message": "Not enough currency"}

        currency_field = shop_item.price_currency
        if currency_field == "orbs":
            removed = await self.economy.remove_orbs(user_id, total_price)
        elif currency_field == "gems":
            removed = await self.user_repo.add_gems(user_id, -total_price)
        else:
            return {"success": False, "message": "Unsupported currency"}

        if not removed:
            return {"success": False, "message": "Transaction failed"}

        await self.item_repo.add_to_inventory(user_id, item_id, quantity)

        purchase = PurchaseLog(
            purchase_id=f"pur_{user_id}_{item_id}_{int(datetime.utcnow().timestamp())}",
            user_id=user_id,
            item_id=item_id,
            quantity=quantity,
            currency=shop_item.price_currency,
            total_price=total_price,
        )
        await self.shop_repo.log_purchase(purchase)

        if shop_item.stock != -1:
            shop_item.stock -= quantity
            await self.shop_repo.update_shop("main", {"items": [si.model_dump() for si in shop.items]})

        return {"success": True, "message": f"Purchased {quantity}x item(s)", "item_name": shop_item.name}

    async def refresh_shop(self, shop_id: str = "main") -> bool:
        all_items = await self.item_repo.get_all_items()
        selected = random.sample(all_items, min(10, len(all_items)))
        shop_items = [ShopItem(
            item_id=item.item_id,
            name=item.name,
            description=item.description,
            type=item.type,
            rarity=item.rarity,
            price_amount=item.buy_price,
        ) for item in selected]

        return await self.shop_repo.update_shop(shop_id, {
            "items": [si.model_dump() for si in shop_items],
            "last_refresh": datetime.utcnow(),
            "next_refresh": datetime.utcnow() + timedelta(hours=Config.SHOP_REFRESH_HOURS),
        })
