import streamlit as st
import pandas as pd
import pickle
from pathlib import Path
import calendar

st.set_page_config(page_title='Capital Bikeshare Demand Planner', layout='centered')
folder = Path(__file__).parent
with open(folder / 'model.pkl', 'rb') as file:
    model = pickle.load(file)
summary = pd.read_csv(folder / 'historical_test_summary.csv', dtype={'Group': str})

st.title('Capital Bikeshare Demand & Revenue Planner')
st.caption('Historical model trained on 2011–2012 rental activity. For planning and pricing scenarios, not current live demand.')
st.header('1. Select operating conditions')
months = list(calendar.month_name)[1:]
days = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
hours = [f'{h % 12 or 12}:00 {"AM" if h < 12 else "PM"}' for h in range(24)]
a,b = st.columns(2)
hr = a.selectbox('Hour', range(24), index=8, format_func=lambda h: hours[h])
month = b.selectbox('Month', months)
day = a.selectbox('Day of week', days, index=1)
holiday = b.checkbox('Public holiday')
workingday = int(day not in ['Saturday','Sunday'] and not holiday)
st.caption('Working day: ' + ('Yes' if workingday else 'No'))
monthly = summary[(summary.Predictor == 'Month') & (summary.Group == month[:3])].iloc[0]
# Preserve the existing app conversion; observed ranges are not physical limits.
def fahrenheit(x):
    return (x * 47 - 8) * 9/5 + 32
lo = fahrenheit(monthly.Temp_min_normalized)
hi = fahrenheit(monthly.Temp_max_normalized)
temp = st.slider('Temperature (°F)', 18, 102, int(round(fahrenheit(monthly.Temp_avg_normalized))), key='temperature_'+month)
st.caption(f'Historical {month} temperature range: {lo:.0f}–{hi:.0f}°F (estimated conversion).')
if not lo <= temp <= hi:
    st.warning('Temperature is outside the observed monthly historical range. This forecast may be unreliable.')
hum = st.slider('Humidity (%)', 0, 100, int(round(monthly.Hum_avg)), key='humidity_'+month)
st.caption(f'Historical {month} humidity: {monthly.Hum_min:.0f}–{monthly.Hum_max:.0f}% (average {monthly.Hum_avg:.0f}%).')
if not monthly.Hum_min <= hum <= monthly.Hum_max:
    st.warning('Humidity is outside the observed monthly range.')
weather = st.selectbox('Weather', ['Clear','Mist or cloudy','Rain or snow'])
weather_code = ['Clear','Mist or cloudy','Rain or snow'].index(weather)+1
frequency = monthly[f'Weather_{weather_code}_pct']
st.caption(f'This weather occurred in {frequency:.1f}% of historical {month} hours.')
if frequency < 1:
    st.warning('This weather was rare or absent in this month in the historical data.')
st.caption('Weather ranges use all 2011–2012 observations; individual ranges do not guarantee a realistic combination.')
new_hour = pd.DataFrame({'hr':[hr], 'mnth':[months.index(month)+1], 'workingday':[workingday], 'temp':[((temp-32)*5/9+8)/47], 'hum':[hum/100], 'weathersit':[['Clear','Mist or cloudy','Rain or snow'].index(weather)+1], 'weekday':[days.index(day)], 'holiday':[int(holiday)]})
prediction = float(model.predict(new_hour)[0])
st.metric('Predicted hourly rentals', f'{prediction:.0f}')
st.caption('Estimated rental starts across the system in one hour. Historical test error: 49 rentals on average.')

st.header('2. Historical demand')
st.write('Actual average rentals for selected conditions in the 2011–2012 test data.')
work = 'Mon–Fri, nonholiday' if workingday else 'Weekend / holiday'
comparisons = [('Hour of day',str(hr),hours[hr]), ('Hour and month',f'{hr}:00 | {month[:3]}',f'{hours[hr]} in {month}'), ('Hour and day of week',f'{hr}:00 | {day[:3]}',f'{hours[hr]} on {day}s'), ('Hour and working day',f'{hr}:00 | {work}',f'{hours[hr]} — {work}')]
rows=[]
for predictor,group,label in comparisons:
    match=summary[(summary.Predictor==predictor)&(summary.Group==group)]
    if not match.empty:
        r=match.iloc[0]
        rows.append({'Historical condition':label,'Actual average':round(r.Avg_actual,1),'Predicted average':round(r.Avg_predicted,1),'Observed hours':int(r.Hours)})
st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
st.caption('Each row averages the same historical hours for actual and predicted rentals, matching only the conditions shown.')

st.header('3. Pricing and revenue strategy')
if prediction < 100: level,fee='Low',.50
elif prediction < 300: level,fee='Normal',1.00
elif prediction < 500: level,fee='High',1.25
else: level,fee='Peak',1.50
a,b=st.columns(2)
a.metric('Demand level',level)
b.metric('Proposed unlock fee',f'${fee:.2f}')
st.caption('Proposed pilot pricing for casual rentals only. Registered-rider prices stay unchanged.')
with st.expander('Pricing rules'):
    st.write('Below 100 rentals: $0.50 | 100–299: $1.00 | 300–499: $1.25 | 500+: $1.50')
with st.expander('Revenue assumptions'):
    # Use the ratio of rental counts, not the mean of hourly percentages.
    candidates = [
        ('2012 casual share detailed', f'{hr}|{months.index(month)+1}|{days.index(day)}|{workingday}', 'hour, month, weekday and working-day status'),
        ('2012 casual share hour workingday', f'{hr}|{workingday}', 'hour and working-day status'),
        ('2012 casual share hour', str(hr), 'hour'),
        ('2012 casual share overall', 'all', 'all 2012 rentals')]
    for kind, group, basis in candidates:
        match = summary[(summary.Predictor == kind) & (summary.Group == group)]
        if not match.empty:
            historical_share = float(match.iloc[0].Casual_share_pct)
            break
    st.caption(f'2012 historical casual share: {historical_share:.2f}% (matched by {basis}).')
    share=st.slider('Estimated casual-rental share (%)',0.0,100.0,round(historical_share,2),step=0.01,key=f'casual_{hr}_{month}_{day}_{workingday}')/100
    st.caption('For this hypothetical pricing scenario, casual rentals are treated as eligible for the unlock fee; actual payment plans are not identified in the dataset.')
    duration=st.slider('Average ride duration (minutes)',5,60,20)
    ebike=st.slider('Estimated e-bike share (%)',0,100,30)/100
    response=st.slider('Assumed change in casual-rental demand (%)',-30,30,0)/100
rate=.15*(1-ebike)+.35*ebike
rides=prediction*share
new_rides=rides*(1+response)
base=rides*(1+duration*rate)
proposed=new_rides*(fee+duration*rate)
a,b=st.columns(2)
a.metric('Standard estimated revenue',f'${base:,.2f}')
b.metric('Proposed estimated revenue',f'${proposed:,.2f}',f'{proposed-base:+,.2f}')
st.caption(f'Assumes {share:.2%} casual rentals, {duration} min per ride, {ebike:.0%} e-bikes and {response:+.0%} demand change. Assumed standard fee: $1; classic $0.15/min; e-bike $0.35/min. Estimated casual-rental revenue only; operating costs and registered-rider revenue are excluded.')
# Compare the proposed price with standard pricing at the same ride mix.
standard_per_ride = 1 + duration * rate
proposed_per_ride = fee + duration * rate
required_change = standard_per_ride / proposed_per_ride - 1
if rides > 0:
    required_rides = rides * (1 + required_change)
    st.write(f'**Expected casual rentals:** {rides:.1f} at standard pricing; {new_rides:.1f} under the proposed pricing scenario.')
    if required_change > 0:
        additional = required_rides - rides
        st.write(f'**To justify the discount:** Attract {additional:.1f} additional expected casual rentals this hour ({required_change:.2%} increase), bringing expected casual rentals to {required_rides:.1f} to maintain ${base:,.2f} in revenue.')
    elif required_change < 0:
        allowable_loss = rides - required_rides
        st.write(f'**To justify the higher price:** Expected casual rentals can fall by up to {allowable_loss:.1f} this hour ({-required_change:.2%} decrease). At least {required_rides:.1f} expected casual rentals are needed to maintain ${base:,.2f} in revenue.')
    else:
        st.write(f'**Revenue break-even:** Maintain {rides:.1f} expected casual rentals this hour to preserve ${base:,.2f} in revenue. No price change is proposed.')
    st.caption('Ride counts are expected averages, so fractional rides are possible. The demand change is measured against expected casual rentals at standard pricing, not all rentals.')
    if fee == 1:
        st.info('Retain standard pricing. No unlock fee change is proposed.')
    elif proposed > base + 0.005:
        st.success('Consider testing the proposed price: estimated revenue increases under your assumptions.')
    elif proposed < base - 0.005:
        st.warning('Retain standard pricing under these assumptions: the proposed price reduces estimated revenue.')
    else:
        st.info('The proposed price approximately breaks even on revenue.')
else:
    st.info('No casual rentals are estimated; there is no revenue opportunity to compare.')
if fee < 1:
    st.caption('Off-peak discounts aim to attract additional riders and improve bike utilization. Test whether the extra demand offsets the discount.')
st.caption('Demand response is an assumption, not a model prediction. Break-even estimates hold ride duration and bike mix constant.')
st.caption('Before adoption: retrain on recent data and pilot pricing to measure customer response and affordability.')
