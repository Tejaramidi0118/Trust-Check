import { createWalletClient, custom, parseEther, stringToHex } from 'viem';
import { polygonAmoy } from 'viem/chains';

// Define Chain
const CHAIN = polygonAmoy;

export const BlockchainService = {
    // Check if wallet is visible
    isWalletDetected: () => typeof window !== 'undefined' && !!(window as any).ethereum,

    // Connect Wallet
    connectWallet: async () => {
        if (!BlockchainService.isWalletDetected()) {
            throw new Error("No crypto wallet found. Please install MetaMask.");
        }
        const walletClient = createWalletClient({
            chain: CHAIN,
            transport: custom((window as any).ethereum)
        });

        // Request accounts
        const [address] = await walletClient.requestAddresses();
        return address;
    },

    // Switch Chain
    switchToNetwork: async () => {
        try {
            await (window as any).ethereum.request({
                method: 'wallet_switchEthereumChain',
                params: [{ chainId: `0x${CHAIN.id.toString(16)}` }],
            });
        } catch (switchError: any) {
            // This error code 4902 indicates that the chain has not been added to MetaMask.
            if (switchError.code === 4902) {
                await (window as any).ethereum.request({
                    method: 'wallet_addEthereumChain',
                    params: [
                        {
                            chainId: `0x${CHAIN.id.toString(16)}`,
                            chainName: CHAIN.name,
                            rpcUrls: CHAIN.rpcUrls.default.http,
                            nativeCurrency: CHAIN.nativeCurrency,
                            blockExplorerUrls: [CHAIN.blockExplorers?.default.url],
                        },
                    ],
                });
            } else {
                throw switchError;
            }
        }
    },

    // Anchor Hash to Blockchain
    // This sends a self-transaction with the Hash as input data
    anchorEvidence: async (hash: string) => {
        const address = await BlockchainService.connectWallet();
        await BlockchainService.switchToNetwork();

        const walletClient = createWalletClient({
            chain: CHAIN,
            transport: custom((window as any).ethereum)
        });

        // Hex encode the hash to store on-chain
        const data = stringToHex(hash);

        // Send transaction to Burn Address (0xdead) to avoid "internal account" RPC errors
        // created when sending to self with data on some networks/wallets.
        const hashTx = await walletClient.sendTransaction({
            account: address,
            to: '0x000000000000000000000000000000000000dEaD' as `0x${string}`,
            value: 0n,
            data: data,
            chain: CHAIN,
            kzg: undefined
        });

        return hashTx; // Returns the Transaction Hash (TX ID)
    },

    getExplorerLink: (txId: string) => {
        return `${CHAIN.blockExplorers?.default.url}/tx/${txId}`;
    }
};
