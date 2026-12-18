INSERT INTO billing.subscription_plan(code,name,description,amount,currency,billing_interval,seat_limit,features_json)
VALUES
 ('starter','Starter','Small team plan',0,'INR','monthly',3,'{"gig_marketplace":true,"analytics":"basic"}'::jsonb),
 ('growth','Growth','Growing recruitment team',2999,'INR','monthly',15,'{"gig_marketplace":true,"sourcing":true,"analytics":"advanced"}'::jsonb),
 ('enterprise','Enterprise','Larger recruitment organisation',9999,'INR','monthly',100,'{"gig_marketplace":true,"sourcing":true,"analytics":"advanced","priority_support":true}'::jsonb)
ON CONFLICT(code) DO NOTHING;
INSERT INTO licensing.licence_plan(code,name,seat_limit,device_limit_per_user,price,currency)
VALUES ('starter','Starter',3,2,0,'INR'),('growth','Growth',15,3,2999,'INR'),('enterprise','Enterprise',100,5,9999,'INR')
ON CONFLICT(code) DO NOTHING;
INSERT INTO comms.faq(question,answer,category,sort_order)
VALUES
 ('How do I apply for a gig?','Create a gig worker profile, add availability and apply to an open gig.','gig',1),
 ('How are subscription payments handled?','Payments are processed by the configured payment provider. Talentra stores payment references and status, not card details.','billing',2),
 ('How do I contact support?','Create a support ticket from the support section of your account.','support',3)
ON CONFLICT DO NOTHING;
