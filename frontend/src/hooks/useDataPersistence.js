import { useState, useEffect } from 'react';
import { storageUtils } from '../utils/storageUtils';
import { getHoldings, addHolding, getFundHoldings, addFundHolding } from '../services/api';

export const useDataPersistence = () => {
    const [isRestoring, setIsRestoring] = useState(false);

    useEffect(() => {
        const restoreData = async () => {
            setIsRestoring(true);
            try {
                // 1. Check Holdings
                try {
                    const serverHoldings = await getHoldings();
                    if (!serverHoldings.data || serverHoldings.data.length === 0) {
                        const localHoldings = storageUtils.load('holdings', []);
                        if (localHoldings && localHoldings.length > 0) {
                            console.log('Restoring holdings from local storage...');
                            // Batch restore (sequentially to avoid race conditions if backend is simple)
                            for (const h of localHoldings) {
                                await addHolding({
                                    code: h.stock_code,
                                    cost: h.cost_price,
                                    amount: h.quantity
                                });
                            }
                            console.log('Holdings restored.');
                        }
                    }
                } catch (e) {
                    console.error('Error checking/restoring holdings:', e);
                }

                // 2. Check Funds
                try {
                    const serverFunds = await getFundHoldings();
                    if (!serverFunds.data || serverFunds.data.length === 0) {
                        const localFunds = storageUtils.load('funds', []);
                        if (localFunds && localFunds.length > 0) {
                            console.log('Restoring funds from local storage...');
                            for (const f of localFunds) {
                                await addFundHolding({
                                    code: f.code,
                                    name: f.name,
                                    cost: f.cost,
                                    amount: f.holding_amount || f.amount // Handle potential naming diff
                                });
                            }
                            console.log('Funds restored.');
                        }
                    }
                } catch (e) {
                    console.error('Error checking/restoring funds:', e);
                }

            } catch (err) {
                console.error('Global restoration failed:', err);
            } finally {
                setIsRestoring(false);
            }
        };

        restoreData();
    }, []);

    return { isRestoring };
};