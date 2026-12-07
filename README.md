# AnchorVaultCoin

**Non-custodial crypto vault for ERC-20 assets on Ethereum Mainnet.**

AnchorVaultCoin adds an additional security layer for storing and managing crypto assets.

## Status

* **Network:** Ethereum Mainnet
* **Security audit:** Hexens — completed, 0 Critical / 0 High
* **Contract source:** verified on Etherscan
* **Product:** Mainnet release
* **Vault dashboard:** `pulse.html`

## Contracts

Verify these addresses before every interaction. Any other address is not this project.

**Vault — AnchorVaultCoin:**
`0xAc362D7bFCe7a4475873C37A0A96F2CE5C00E929`
https://etherscan.io/address/0xAc362D7bFCe7a4475873C37A0A96F2CE5C00E929#code

**Token — ANCR:**
`0x52FBd42e9c9CBD3E1CED969EE4245C0e6ED9219B`
https://etherscan.io/token/0x52FBd42e9c9CBD3E1CED969EE4245C0e6ED9219B#code

Both contracts are verified on Etherscan — the source code published there matches
the bytecode running on Ethereum Mainnet, so it can be read and checked by anyone.

## Supported assets

AnchorVaultCoin supports multiple ERC-20 assets, including:

**ANCR, WETH, USDC, USDT, WBTC, DAI, UNI, AAVE, stETH, wstETH, rETH, RPL, USDe, LINK**

The supported asset list may expand over time.

## Vault Dashboard (pulse.html)

A single-page web panel for the vault contract. It never creates or stores keys: it only connects to **your own wallet** and every transaction is signed in that wallet.

* **Wallets:** browser extensions (MetaMask, Rabby, Coinbase Wallet, Trust, OKX and others via EIP-6963) and **WalletConnect** for phone wallets (QR code).
* **WalletConnect:** the library is hosted on the site itself (`walletconnect-provider.min.js`, no CDN) and is loaded only when you choose WalletConnect. It uses WalletConnect's relay servers; your keys stay in your wallet. The project ID is public and restricted to `anchorvaultcoin.com`.
* **Languages:** Russian, English, Chinese.
* **Content Security Policy:** scripts only from the site itself; frames only for WalletConnect's origin verification.
* **Test it free:** Sepolia demo with a token faucet, Bitcoin signet and Litecoin testnet4 — https://anchorvaultcoin.com/test.html

## Applications

* **Web:** AnchorVaultCoin Vault Dashboard
* **Android:** `AnchorVaultCoin.apk`
* **Linux:** `AnchorVaultCoin-Linux.deb`
* **Windows:** `AnchorVaultCoin-Setup-Windows.exe`
* **macOS:** `AnchorVaultCoin-Mac.dmg`

Always verify application checksums before use.

## Official links
**Test it free (testnets):**
https://anchorvaultcoin.com/test.html

**Website:**
https://anchorvaultcoin.com

**Website:**
https://anchorvaultcoin-hash.github.io/anchor-vault-frontend/

**Vault Dashboard:**
https://anchorvaultcoin-hash.github.io/anchor-vault-frontend/pulse.html

**Security audit (Hexens, PDF, 3.2 MB):**
https://anchorvaultcoin-hash.github.io/anchor-vault-frontend/hexens-audit-anchorvaultcoin-2026-08-10.pdf

**Telegram:**
https://t.me/AnchorVaultCoin

**X:**
https://x.com/AnchorVaultcoin

**GitHub:**
https://github.com/anchorvaultcoin-hash/anchor-vault-frontend

## Security

Use only the official https://anchorvaultcoin.com website, official project accounts and official application releases.

Never trust cloned websites, modified applications, unofficial contract addresses or links received from unknown sources.

Always verify the contract address and application checksum before interacting with the project.

## Copyright

**© 2026 AnchorVaultCoin. All rights reserved.**

AnchorVaultCoin, the AnchorVaultCoin name, branding, logos, visual identity, original website content, application interfaces, software, documentation and other original project materials are protected by applicable copyright and intellectual-property laws.

No part of the project may be copied, reproduced, redistributed, modified, republished, rebranded, impersonated or used to create a competing or fraudulent version without prior written permission from the rights holder.

This repository does not grant permission to reproduce or distribute the AnchorVaultCoin product, branding or proprietary materials.

Smart contract source code is publicly available: https://github.com/anchorvaultcoin-hash/anchor-vault-v45 (licensed under BUSL-1.1).

**AnchorVaultCoin**
Secure your crypto with an additional layer of protection.
